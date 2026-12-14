"""전체 재현을 명령 하나로: 가상환경·패키지 설치 → 합성 데이터 생성 → dbt 빌드(품질 게이트 포함)
→ 문서 → 평가 → 페이지 생성 → 결과 화면 열기.

    python run_all.py              # Windows (macOS·Linux는 python3)
    python run_all.py --no-serve   # 끝난 뒤 화면을 띄우지 않음
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
REQUIRED = ("dbt", "duckdb", "sqlglot", "pandas", "pyarrow", "yaml")


def ensure_env():
    """필요한 패키지가 없으면 .venv를 만들어 설치하고, 그 Python으로 다시 실행한다."""
    import importlib.util
    if all(importlib.util.find_spec(m) for m in REQUIRED):
        return
    vpy = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if Path(sys.prefix).resolve() == VENV.resolve():
        sys.exit("가상환경에 패키지가 없습니다. requirements.txt 설치 오류를 확인하세요.")
    if not vpy.exists():
        print("[준비] 가상환경(.venv) 생성 중...", flush=True)
        import venv
        venv.create(VENV, with_pip=True)
    ready = subprocess.run([str(vpy), "-c", "import " + ", ".join(REQUIRED)], capture_output=True).returncode == 0
    if ready:
        sys.exit(subprocess.run([str(vpy), str(Path(__file__).resolve()), *sys.argv[1:]]).returncode)
    print("[준비] 패키지 설치 중 (최초 1회, 약 1분)...", flush=True)
    r = subprocess.run([str(vpy), "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")])
    if r.returncode != 0:
        sys.exit("패키지 설치에 실패했습니다. 네트워크와 Python 버전(3.11 이상)을 확인하세요.")
    sys.exit(subprocess.run([str(vpy), str(Path(__file__).resolve()), *sys.argv[1:]]).returncode)


if __name__ == "__main__":
    ensure_env()

PY = sys.executable
DBT = shutil.which("dbt", path=str(Path(PY).parent)) or shutil.which("dbt")
LOG = ROOT / "run_all.log"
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
    LOG.write_text("", encoding="utf-8")
    wh = ROOT / "data" / "warehouse.duckdb"
    if wh.exists():
        wh.unlink()
    start = time.time()
    for label, cmd, cwd in STEPS:
        t = time.time()
        print(f"[{label}] ...", end=" ", flush=True)
        for c in MULTI.get(label, [cmd]):
            with open(LOG, "a", encoding="utf-8") as log:
                r = subprocess.run(c, cwd=cwd, env=ENV, stdout=log, stderr=subprocess.STDOUT)
            if r.returncode != 0:
                tail = LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-30:]
                print("\n".join(tail))
                sys.exit(f"[{label}] 실패: {' '.join(map(str, c))} (전체 로그: run_all.log)")
        print(f"완료 ({time.time() - t:.0f}초)", flush=True)
    print(f"\n완료 ({(time.time() - start) / 60:.1f}분). 결과물: index.html, catalog.html, dbt-docs.html, reports/kpi.json")
    if "--no-serve" not in sys.argv:
        subprocess.run([PY, str(ROOT / "serve.py")], cwd=ROOT)


if __name__ == "__main__":
    main()
