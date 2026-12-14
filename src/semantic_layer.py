"""Metric view(YAML) → SQL 컴파일러 (로컬 검증용).

Databricks에서는 metric view를 Unity Catalog에 등록하고 `SELECT dim, MEASURE(m) FROM view GROUP BY ALL`로 조회한다.
로컬(DuckDB)에서는 같은 YAML을 이 모듈이 SQL로 펼쳐 실행해, 정의가 정답 지표와 일치하는지 검증한다.
지원 범위: source, filter, joins(LEFT JOIN), fields, measures(MEASURE() 참조 포함).
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
VIEW_DIR = ROOT / "semantic" / "metric_views"
MEASURE_REF = re.compile(r"MEASURE\((\w+)\)", re.I)


def load_views() -> dict[str, dict]:
    views = {}
    for p in sorted(VIEW_DIR.glob("*.yaml")):
        v = yaml.safe_load(p.read_text())
        v["name"] = p.stem
        views[p.stem] = v
    return views


def local_table(fqn: str) -> str:
    """catalog.schema.table → schema.table (로컬 DuckDB에는 카탈로그 계층이 없음)."""
    parts = fqn.split(".")
    return ".".join(parts[-2:])


def _measure_expr(view: dict, name: str, depth: int = 0) -> str:
    if depth > 5:
        raise ValueError("MEASURE 참조 깊이 초과")
    m = next(x for x in view["measures"] if x["name"] == name)
    return MEASURE_REF.sub(lambda g: f"({_measure_expr(view, g.group(1), depth + 1)})", m["expr"])


def compile_query(view: dict, fields: list[str], measures: list[str], where: str | None = None) -> str:
    fmap = {f["name"]: f["expr"] for f in view["fields"]}
    sel = [f"{fmap[f]} AS {f}" for f in fields]
    sel += [f"CAST({_measure_expr(view, m)} AS DOUBLE) AS {m}" for m in measures]
    sql = f"SELECT {', '.join(sel)}\nFROM {local_table(view['source'])} AS source"
    for j in view.get("joins", []) or []:
        on = j.get("on", j.get(True))  # YAML 1.1에서 on 키가 bool로 읽히는 경우 대비
        sql += f"\nLEFT JOIN {local_table(j['source'])} AS {j['name']} ON {on}"
    conds = [c for c in (view.get("filter"), where) if c]
    if conds:
        sql += "\nWHERE " + " AND ".join(f"({c})" for c in conds)
    if fields:
        sql += "\nGROUP BY ALL\nORDER BY " + ", ".join(str(i + 1) for i in range(len(fields)))
    return sql


def databricks_ddl(view: dict, target_schema: str = "securities.semantic") -> str:
    body = {k: v for k, v in view.items() if k != "name"}
    return (f"CREATE OR REPLACE VIEW {target_schema}.{view['name']}\nWITH METRICS\nLANGUAGE YAML\nAS $$\n"
            + yaml.safe_dump(body, allow_unicode=True, sort_keys=False) + "$$;")


if __name__ == "__main__":
    import duckdb
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    v = load_views()["trading_metrics"]
    q = compile_query(v, ["trade_date", "venue"], ["trade_value_krw", "trading_customers", "avg_trade_value_krw"])
    print(q)
    print(con.sql(q).limit(5))
