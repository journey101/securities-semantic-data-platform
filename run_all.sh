#!/usr/bin/env bash
# 전체 재현: 합성 데이터 생성 → dbt 빌드(품질 게이트 포함) → 문서 → 평가 → 페이지 생성
set -euo pipefail
cd "$(dirname "$0")"
export DBT_PROFILES_DIR="$PWD/dbt"
python src/gen_calendar.py
python src/gen_data.py
rm -f data/warehouse.duckdb
(cd dbt && dbt build && dbt docs generate --static)
python src/check_docs.py
python src/lineage.py
python src/build_catalog.py
(cd src && python eval_semantic.py && python eval_quality_gate.py && python eval_lineage.py)
python src/build_site.py
echo "완료: index.html, catalog.html, dbt-docs.html, reports/kpi.json"
