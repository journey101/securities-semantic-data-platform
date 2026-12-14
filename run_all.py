"""전체 재현: 합성 데이터 생성 → dbt 빌드(품질 게이트 포함) → 문서 → 평가 → 페이지 생성.

    python run_all.py      # Windows
    python3 run_all.py     # macOS·Linux
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
DBT = shutil.which("dbt", path=str(Path(PY).parent)) or shutil.which("dbt")
ENV = dict(os.environ, DBT_PROFILES_DIR=str(ROOT / "dbt"), PYTHONIOENCODING="utf-8")

STEPS = [
    ("1/8 시장 달력·기준 정보 생성", [PY, "src/gen_calendar.py"], ROOT),
    ("2/8 합성 원천 데이터 생성", [PY, "src/gen_data.py"], ROOT),
    ("3/8 dbt build (모델·품질 검사)", [DBT, "build"], ROOT / "dbt"),
    ("4/8 dbt 문서 생성", [DBT, "docs", "generate", "--static"], ROOT / "dbt"),
    ("5/8 문서화 게이트·컬럼 리니지", None, ROOT),
    ("6/8 지표 카탈로그", [PY, "src/build_catalog.py"], ROOT),
    ("7/8 평가 3종 (Semantic Layer·품질 게이트·리니지)", None, ROOT / "src"),
    ("8/8 대시보드·카탈로그 페이지 생성", [PY, "src/build_site.py"], ROOT),
]
MULTI = {
    "5/8 문서화 게이트·컬럼 리니지": [[PY, "src/check_docs.py"], [PY, "src/lineage.py"]],
    "7/8 평가 3종 (Semantic Layer·품질 게이트·리니지)": [[PY, "eval_semantic.py"], [PY, "eval_quality_gate.py"], [PY, "eval_lineage.py"]],
}


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if DBT is None:
        sys.exit("dbt를 찾을 수 없습니다. 가상환경을 켠 뒤 pip install -r requirements.txt 를 먼저 실행하세요.")
    wh = ROOT / "data" / "warehouse.duckdb"
    if wh.exists():
        wh.unlink()
    start = time.time()
    for label, cmd, cwd in STEPS:
        t = time.time()
        print(f"[{label}] 실행 중...", flush=True)
        for c in MULTI.get(label, [cmd]):
            r = subprocess.run(c, cwd=cwd, env=ENV)
            if r.returncode != 0:
                sys.exit(f"[{label}] 실패: {' '.join(map(str, c))}")
        print(f"[{label}] 완료 ({time.time() - t:.0f}초)", flush=True)
    print(f"\n완료 ({(time.time() - start) / 60:.1f}분). 결과 화면을 보려면: python serve.py (macOS·Linux는 python3 serve.py)")
    print("결과물: index.html, catalog.html, dbt-docs.html, reports/kpi.json")


if __name__ == "__main__":
    main()
