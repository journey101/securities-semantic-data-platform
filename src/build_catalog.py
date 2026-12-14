"""의미 계층 카탈로그 생성: 사람이 읽고 LLM이 이해할 수 있는 지표·컬럼 문서.

입력: metric view YAML, dbt manifest(설명·meta·테스트), 컬럼 리니지
출력: reports/semantic_catalog.json (대시보드·검색 페이지용), docs/semantic_catalog.md (LLM 컨텍스트용 문서)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from lineage import build_lineage, transitive
from semantic_layer import compile_query, databricks_ddl, load_views

ROOT = Path(__file__).resolve().parents[1]


def main():
    man = json.loads((ROOT / "dbt" / "target" / "manifest.json").read_text())
    direct, model_inputs, schema = build_lineage()
    closure = transitive(direct)
    views = load_views()

    # 모델 문서
    models, tests_by_model = [], {}
    for nid, n in man["nodes"].items():
        if n["resource_type"] == "test":
            for dep in n["depends_on"]["nodes"]:
                tests_by_model.setdefault(dep, []).append(n["name"])
    total_cols = described = 0
    for nid, n in man["nodes"].items():
        if n["resource_type"] != "model" or n["schema"] not in ("standard", "consumption"):
            continue
        cols = []
        key = f"{n['schema']}.{n['name']}"
        for c in schema.get(key, []):
            desc = n["columns"].get(c, {}).get("description", "")
            total_cols += 1
            described += bool(desc)
            ups = sorted(u for u in closure.get(f"{key}.{c}", ()) if u.startswith("bronze."))
            cols.append(dict(name=c, type=n["columns"].get(c, {}).get("data_type"), description=desc, sources=ups))
        models.append(dict(name=n["name"], layer=n["schema"], description=n["description"].strip(), meta=n["meta"],
                           contract=n["config"].get("contract", {}).get("enforced", False),
                           tests=sorted(set(tests_by_model.get(nid, []))), inputs=model_inputs[key], columns=cols))

    # 지표 문서
    metrics, measure_total, measure_documented = [], 0, 0
    for name, v in views.items():
        src = ".".join(v["source"].split(".")[-2:])
        joins = {j["name"]: ".".join(j["source"].split(".")[-2:]) for j in v.get("joins", []) or []}
        filt = v.get("filter")
        fields = [dict(name=f["name"], display_name=f.get("display_name"), expr=f["expr"],
                       comment=f.get("comment", ""), synonyms=f.get("synonyms", [])) for f in v["fields"]]
        for m in v["measures"]:
            measure_total += 1
            measure_documented += bool(m.get("display_name") and m.get("synonyms"))
            text = m["expr"] + " " + (filt or "")
            refs = set()
            for col in schema.get(src, []):
                if re.search(rf"\b{col}\b", text):
                    refs.add(f"{src}.{col}")
            for mm in re.findall(r"MEASURE\((\w+)\)", m["expr"]):
                e2 = next(x["expr"] for x in v["measures"] if x["name"] == mm)
                refs |= {f"{src}.{col}" for col in schema.get(src, []) if re.search(rf"\b{col}\b", e2)}
            bronze = sorted({u for r in refs for u in closure.get(r, ()) if u.startswith("bronze.")})
            dims = [v["fields"][0]["name"]]
            metrics.append(dict(view=name, name=m["name"], display_name=m.get("display_name"), expr=m["expr"],
                                comment=m.get("comment", ""), synonyms=m.get("synonyms", []), filter=filt,
                                source=v["source"], view_comment=v.get("comment", "").strip(),
                                databricks_query=f"SELECT {dims[0]}, MEASURE({m['name']}) AS {m['name']}\nFROM securities.semantic.{name}\nGROUP BY ALL",
                                local_sql=compile_query(v, dims, [m["name"]]),
                                fields=[f["name"] for f in fields], upstream_columns=sorted(refs), bronze_columns=bronze))
        (ROOT / "semantic" / "ddl").mkdir(exist_ok=True)
        (ROOT / "semantic" / "ddl" / f"{name}.sql").write_text(databricks_ddl(v) + "\n")
    out = dict(metrics=metrics, models=models,
               completeness=dict(columns=total_cols, described=described,
                                 measures=measure_total, measures_documented=measure_documented,
                                 views=len(views)),
               views={k: dict(comment=v.get("comment", "").strip(), source=v["source"], filter=v.get("filter"),
                              fields=[dict(name=f["name"], display_name=f.get("display_name"), expr=f["expr"],
                                           comment=f.get("comment", ""), synonyms=f.get("synonyms", [])) for f in v["fields"]])
                      for k, v in views.items()})
    (ROOT / "reports" / "semantic_catalog.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))

    # LLM 컨텍스트용 마크다운
    md = ["# 지표 카탈로그 (Semantic Layer)", "",
          "이 문서는 metric view YAML과 dbt 메타데이터에서 자동 생성된다. 질문을 SQL로 바꿀 때 지표 정의·제외 조건·차원을 이 문서 기준으로 사용한다.", ""]
    for name, v in views.items():
        md += [f"## {name}", "", v.get("comment", "").strip(), "", f"- 원천: `{v['source']}`", f"- 공통 조건: `{v.get('filter')}`", "",
               "| 측정값 | 표시명 | 정의(expr) | 동의어 |", "|---|---|---|---|"]
        for m in v["measures"]:
            md.append(f"| `{m['name']}` | {m.get('display_name','')} | `{m['expr']}` | {', '.join(m.get('synonyms', []))} |")
        md += ["", "| 필드 | 표시명 | 정의(expr) | 설명 |", "|---|---|---|---|"]
        for f in v["fields"]:
            md.append(f"| `{f['name']}` | {f.get('display_name','')} | `{f['expr']}` | {f.get('comment','')} |")
        md.append("")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "semantic_catalog.md").write_text("\n".join(md))
    print(json.dumps(out["completeness"], ensure_ascii=False), len(metrics), "metrics")


if __name__ == "__main__":
    main()
