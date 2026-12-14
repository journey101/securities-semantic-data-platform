"""컬럼 단위 리니지와 변경 영향도 분석.

- dbt manifest의 컴파일 SQL을 sqlglot으로 파싱해 출력 컬럼별 입력 컬럼(투영 의존)을 추출
- WHERE·JOIN·GROUP BY·윈도 정렬 등 행 선택에 쓰인 입력 컬럼(행 의존)은 해당 모델의 모든 출력 컬럼에 적용
- 모델 간 의존을 따라 전이 폐포를 계산해 원천 컬럼 → 표준·소비 마트 컬럼 → metric view 지표까지 추적
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import duckdb
import sqlglot
from sqlglot import exp
from sqlglot.lineage import lineage
from sqlglot.optimizer.qualify import qualify

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "dbt" / "target"


def load_graph():
    man = json.loads((TARGET / "manifest.json").read_text())
    cat = json.loads((TARGET / "catalog.json").read_text())
    rel2key, schema, nodes = {}, {}, {}
    for sid, s in man["sources"].items():
        key = f"bronze.{s['name']}"
        rel2key[s["relation_name"]] = key
        loc = s["relation_name"]
        cols = [r[0] for r in duckdb.connect().execute(f"describe select * from {loc.replace('../data', str(ROOT / 'data'))}").fetchall()]
        schema[key] = cols
    for nid, n in man["nodes"].items():
        if n["resource_type"] not in ("model", "seed"):
            continue
        key = f"{n['schema']}.{n['name']}"
        rel2key[n["relation_name"]] = key
        c = cat["nodes"].get(nid)
        schema[key] = [k.lower() for k in (c["columns"] if c else {})]
        if n["resource_type"] == "model":
            nodes[key] = n
    return man, rel2key, schema, nodes


def normalize_sql(sql: str, rel2key: dict) -> str:
    for rel, key in sorted(rel2key.items(), key=lambda x: -len(x[0])):
        sql = sql.replace(rel, key)
    sql = re.sub(r"--[^\n]*", "", sql)
    return sql


def schema_dict(schema: dict) -> dict:
    out = defaultdict(dict)
    for key, cols in schema.items():
        s, t = key.split(".")
        out[s][t] = {c: "VARCHAR" for c in cols}
    return dict(out)


def projection_deps(sql: str, col: str, sch: dict) -> set[str]:
    deps = set()
    try:
        node = lineage(col, sql, schema=sch, dialect="duckdb")
    except Exception:
        return deps
    for n in node.walk():
        if not n.downstream and isinstance(n.source, exp.Table):
            t = n.source
            name = n.name.split(".")[-1]
            if t.db:
                deps.add(f"{t.db}.{t.name}.{name}")
    return deps


def _resolve(names: set[str], inputs: list[str], schema: dict) -> set[str]:
    return {f"{key}.{n}" for n in names for key in inputs if n in schema.get(key, [])}


def row_deps(sql: str, inputs: list[str], schema: dict, sch: dict) -> tuple[set[str], dict[str, set[str]]]:
    """행 선택에 쓰인 컬럼(모든 출력 컬럼에 적용)과 LEFT JOIN 조회 조건 컬럼(조회 테이블에서 온 컬럼에만 적용).

    LEFT JOIN은 왼쪽 행을 줄이지 않으므로, 조인 조건은 오른쪽(조회) 테이블에서 가져온 값에만 영향을 준다고 본다.
    CTE에서 만든 컬럼은 CTE 정의를 따라 원 입력 컬럼까지 추적하고, 그 외는 이름으로 입력 테이블에 연결한다.
    """
    tree = sqlglot.parse_one(sql, dialect="duckdb")
    ctes = {c.alias_or_name: c for c in tree.find_all(exp.CTE)}
    alias_map = {t.alias_or_name: t for t in tree.find_all(exp.Table)}

    def resolve(cols) -> set[str]:
        out = set()
        for c in cols:
            t = alias_map.get(c.table) if c.table else None
            if t is not None and not t.db and t.name in ctes:
                q = "WITH " + ", ".join(x.sql(dialect="duckdb") for x in ctes.values()) + f" SELECT {c.name} FROM {t.name}"
                out |= projection_deps(q, c.name, sch)
            elif t is not None and t.db:
                key = f"{t.db}.{t.name}"
                if c.name.lower() in schema.get(key, []):
                    out.add(f"{key}.{c.name.lower()}")
            else:
                out |= {f"{key}.{c.name.lower()}" for key in inputs if c.name.lower() in schema.get(key, [])}
        return out

    rows, lookup = [], defaultdict(list)
    for clause in tree.find_all(exp.Where, exp.Join, exp.Group, exp.Qualify, exp.Window, exp.Having):
        if isinstance(clause, exp.Join):
            on = clause.args.get("on")
            if on is None:
                continue
            cols = list(on.find_all(exp.Column))
            tbl = clause.this
            if (clause.args.get("side") or "").upper() == "LEFT" and isinstance(tbl, exp.Table):
                key = f"{tbl.db}.{tbl.name}" if tbl.db else f"cte:{tbl.name}"
                lookup[key] += cols
                continue
            rows += cols
            continue
        rows += list(clause.find_all(exp.Column))
    return resolve(rows), {k: resolve(v) for k, v in lookup.items()}


def build_lineage():
    man, rel2key, schema, nodes = load_graph()
    sch = schema_dict(schema)
    direct: dict[str, set[str]] = {}
    value_direct: dict[str, set[str]] = {}  # 값이 흘러가는 경로(투영·조회 값)만
    model_inputs = {}
    for key, n in nodes.items():
        sql = normalize_sql(n["compiled_code"], rel2key)
        inputs = [rel2key[man["nodes"][d]["relation_name"]] if d in man["nodes"] else rel2key[man["sources"][d]["relation_name"]]
                  for d in n["depends_on"]["nodes"]]
        model_inputs[key] = inputs
        rdeps, lookup = row_deps(sql, inputs, schema, sch)
        for col in schema[key]:
            pdeps = projection_deps(sql, col, sch)
            extra = set()
            for tkey, cols in lookup.items():
                if tkey.startswith("cte:"):
                    # CTE 조회 결과는 투영 의존으로 바로 구분하기 어려워 보수적으로 행 의존 처리
                    extra |= cols
                elif any(d.startswith(tkey + ".") for d in pdeps):
                    extra |= cols
            direct[f"{key}.{col}"] = pdeps | rdeps | extra
            value_direct[f"{key}.{col}"] = pdeps
    build_lineage.value_direct = value_direct
    return direct, model_inputs, schema


def transitive(direct: dict[str, set[str]]) -> dict[str, set[str]]:
    @lru_cache(None)
    def up(c: str) -> frozenset:
        acc = set()
        for d in direct.get(c, ()):
            acc.add(d)
            acc |= up(d)
        return frozenset(acc)
    return {c: set(up(c)) for c in direct}


def impact(source_col: str, closure: dict) -> list[str]:
    return sorted(c for c, ups in closure.items() if source_col in ups)


def table_level_impact(source_table: str, model_inputs: dict, schema: dict) -> list[str]:
    down, frontier = set(), {source_table}
    while frontier:
        nxt = {m for m, ins in model_inputs.items() if frontier & set(ins)} - down
        down |= nxt
        frontier = nxt
    return sorted(f"{m}.{c}" for m in down for c in schema[m])


def metric_impact(cols: list[str]) -> list[str]:
    """영향받는 컬럼을 쓰는 metric view 지표(필드·측정값)."""
    import yaml
    hit = []
    for p in sorted((ROOT / "semantic" / "metric_views").glob("*.yaml")):
        v = yaml.safe_load(p.read_text())
        src = ".".join(v["source"].split(".")[-2:])
        joins = {j["name"]: ".".join(j["source"].split(".")[-2:]) for j in v.get("joins", []) or []}
        affected = {c.split(".")[-1] for c in cols if c.startswith(src + ".")}
        affected_j = {(a, c.split(".")[-1]) for a, t in joins.items() for c in cols if c.startswith(t + ".")}
        filt = v.get("filter", "") or ""
        filter_hit = any(re.search(rf"\b{re.escape(a)}\b", filt) for a in affected)
        for kind in ("fields", "measures"):
            for m in v.get(kind, []):
                e = m["expr"]
                if filter_hit and kind == "measures" or any(re.search(rf"\b{re.escape(a)}\b", e) for a in affected) \
                        or any(re.search(rf"\b{al}\.{re.escape(c)}\b", e) for al, c in affected_j):
                    hit.append(f"{p.stem}.{m['name']}")
        # MEASURE(x)로 다른 측정값을 참조하는 파생 측정값
        changed = True
        while changed:
            changed = False
            for m in v.get("measures", []):
                k = f"{p.stem}.{m['name']}"
                if k not in hit and any(re.search(rf"MEASURE\({h.split('.')[-1]}\)", m["expr"], re.I)
                                        for h in hit if h.startswith(p.stem + ".")):
                    hit.append(k)
                    changed = True
    return hit


def main():
    direct, model_inputs, schema = build_lineage()
    closure = transitive(direct)
    edges = [dict(target=t, source=s) for t, ss in direct.items() for s in sorted(ss)]
    tables = sorted({k.rsplit(".", 1)[0] for k in direct} | {s.rsplit(".", 1)[0] for ss in direct.values() for s in ss})
    out = dict(column_edges=edges, model_inputs=model_inputs, tables=tables,
               columns={t: schema.get(t, []) for t in tables})
    (ROOT / "reports" / "lineage.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("edges", len(edges), "tables", len(tables))
    for sc in ["bronze.executions.exec_prc", "bronze.fx_rate.deal_bas_r", "bronze.app_events.search_kwd"]:
        cols = impact(sc, closure)
        print(sc, len(cols), cols[:12], metric_impact(cols))


if __name__ == "__main__":
    main()
