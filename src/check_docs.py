"""문서화 게이트: 표준·소비 마트 컬럼 설명, metric view 필드·측정값 설명과 측정값 동의어가 모두 있어야 통과."""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def main():
    man = json.loads((ROOT / "dbt" / "target" / "manifest.json").read_text())
    cat = json.loads((ROOT / "dbt" / "target" / "catalog.json").read_text())
    missing, total = [], 0
    for nid, n in man["nodes"].items():
        if n["resource_type"] == "model" and n["schema"] in ("standard", "consumption"):
            for c in cat["nodes"][nid]["columns"]:
                total += 1
                if not n["columns"].get(c.lower(), {}).get("description"):
                    missing.append(f"{n['name']}.{c}")
    for p in sorted((ROOT / "semantic" / "metric_views").glob("*.yaml")):
        v = yaml.safe_load(p.read_text())
        for kind in ("fields", "measures"):
            for m in v[kind]:
                total += 1
                if not m.get("comment") or not m.get("display_name") or (kind == "measures" and not m.get("synonyms")):
                    missing.append(f"{p.stem}.{m['name']}")
    res = dict(items=total, documented=total - len(missing), missing=missing)
    (ROOT / "reports" / "doc_check.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
