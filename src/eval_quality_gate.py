"""프로젝트 2 평가: 마트 단위 품질 게이트(DQ·SLA·Compliance) 장애 시나리오 탐지.

정상 원천을 복사해 배치일(2026-11-27) 데이터에 장애를 하나씩 주입하고 `dbt build`를 실행한다.
- 기준선: 기존 모니터링(작업 성공 여부 + 원천 파티션 건수 > 0)
- 개선: dbt build의 품질 테스트(유일성·필수값·코드값·참조 무결성·대사·적시성·개인정보)가
        실패하면 하위 마트 생성을 중단해 소비 영역으로 배포하지 않음
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BRONZE = ROOT / "data" / "bronze"
WORK = Path(tempfile.gettempdir()) / "securities_semantic_quality_scenarios"
DBT = shutil.which("dbt", path=str(Path(sys.executable).parent)) or shutil.which("dbt") or "dbt"
DAY = "2026-11-27"
NEXT = "2026-11-28"


def part(b: Path, table: str, dt: str) -> Path:
    return b / table / f"dt={dt}" / "part-000.parquet"


def edit(b: Path, table: str, dt: str, fn):
    p = part(b, table, dt)
    df = pd.read_parquet(p)
    df = fn(df)
    df.to_parquet(p, index=False)


def s_us_late(b):
    edit(b, "executions", NEXT, lambda d: d[d.crncy_cd != "USD"])
    # 11-28 파티션은 미국 체결만 있으므로 빈 파티션 대신 파일을 남기지 않음
    p = part(b, "executions", NEXT)
    if len(pd.read_parquet(p)) == 0:
        shutil.rmtree(p.parent)


def s_duplicate(b):
    src = part(b, "executions", DAY)
    shutil.copy(src, src.with_name("part-001.parquet"))


def s_schema_change(b):
    edit(b, "executions", DAY, lambda d: d.rename(columns={"exec_prc": "exec_unit_prc"}))


def s_new_code(b):
    def f(d):
        idx = d.sample(15, random_state=1).index
        d.loc[idx, "sell_buy_cd"] = "3"
        return d
    edit(b, "executions", DAY, f)


def s_recon_break(b):
    # 11-27 결제분 일부 누락
    def f(d):
        sett = d[d.txn_tp_cd.isin(["30", "40"])]
        return d.drop(sett.sample(25, random_state=2).index)
    edit(b, "cash_txn", DAY, f)


def s_pii(b):
    def f(d):
        idx = d[d.search_kwd.notna()].sample(6, random_state=3).index
        d.loc[idx, "search_kwd"] = ["010-2345-6789 계좌 문의", "내 번호 01098765432", "hong@example.com",
                                    "주민번호 900101-1234567", "010 3456 7890", "abc.def@mail.co.kr"]
        return d
    edit(b, "app_events", DAY, f)


def s_orders_missing(b):
    shutil.rmtree(part(b, "orders", DAY).parent)


def s_session_change(b):
    # 거래소가 세션 시간을 바꿨는데 기준 정보(trading_session)는 갱신되지 않은 상황: 넥스트레이드 08:50~09:00 체결 발생
    def f(d):
        idx = d[(d.exch_cd == "NXT")].sample(12, random_state=4).index
        d.loc[idx, "exec_tm"] = "085530000"
        return d
    edit(b, "executions", DAY, f)


SCENARIOS = [
    ("clean", "정상 배치(오탐 확인)", "-", None),
    ("us_late", "미국 체결 일부 적재 지연(KST 자정 이후분)", "적시성", s_us_late),
    ("duplicate", "체결 파티션 중복 적재", "유일성", s_duplicate),
    ("schema_change", "원천 컬럼명 변경(exec_prc)", "완전성·스키마", s_schema_change),
    ("new_code", "신규 매매구분 코드 유입", "유효성(코드값)", s_new_code),
    ("recon_break", "체결-결제 원장 대사 불일치", "정합성", s_recon_break),
    ("pii", "검색어에 개인정보 유입", "컴플라이언스", s_pii),
    ("orders_missing", "주문 원장 파티션 누락", "참조 무결성", s_orders_missing),
    ("session_change", "거래 세션 시간 변경 미반영", "유효성(기준 정보)", s_session_change),
]


def baseline_monitor(b: Path, wh: Path, env) -> bool:
    """기존 모니터링: 모델 실행 성공 + 배치일 원천 파티션 건수 > 0 → 이상 없으면 False(미탐)."""
    for cmd in ("seed", "run"):
        r = subprocess.run([str(DBT), cmd, "--target-path", str(wh.parent / "target_run"), "-q"],
                           cwd=ROOT / "dbt", env=env, capture_output=True, text=True)
        if r.returncode != 0:
            return True
    for t in ["executions", "orders", "cash_txn", "app_events"]:
        if not part(b, t, DAY).exists() or len(pd.read_parquet(part(b, t, DAY))) == 0:
            return True
    return False


def main():
    import os
    if WORK.exists():
        shutil.rmtree(WORK)
    rows = []
    for key, label, dim, fn in SCENARIOS:
        d = WORK / key
        b = d / "bronze"
        shutil.copytree(BRONZE, b)
        if fn:
            fn(b)
        env = dict(os.environ, BRONZE_DIR=str(b), WAREHOUSE_PATH=str(d / "wh.duckdb"), DBT_PROFILES_DIR=str(ROOT / "dbt"))
        base_detect = baseline_monitor(b, d / "wh.duckdb", env)
        (d / "wh.duckdb").unlink(missing_ok=True)
        tp = d / "target"
        subprocess.run([str(DBT), "build", "--target-path", str(tp), "-q"], cwd=ROOT / "dbt", env=env,
                       capture_output=True, text=True)
        rr = json.loads((tp / "run_results.json").read_text())
        failed = [r["unique_id"].split(".")[2] for r in rr["results"] if r["status"] in ("fail", "error")]
        # Write-Audit-Publish: 검사(audit)가 하나라도 실패하면 소비 마트를 배포(publish)하지 않음
        published = not failed
        # 기준선: 미탐이면 오염된 소비 마트를 그대로 배포
        rows.append(dict(scenario=key, label=label, dimension=dim, baseline_detected=bool(base_detect),
                         gate_detected=bool(failed), failed_checks=sorted(set(failed)),
                         published=published, tests_total=sum(1 for r in rr["results"] if r["unique_id"].startswith("test.")),
                         tests_passed=sum(1 for r in rr["results"] if r["unique_id"].startswith("test.") and r["status"] == "pass")))
        print(json.dumps(rows[-1], ensure_ascii=False))
    inc = [r for r in rows if r["scenario"] != "clean"]
    clean = rows[0]
    summary = dict(
        incidents=len(inc),
        baseline_detected=sum(r["baseline_detected"] for r in inc),
        gate_detected=sum(r["gate_detected"] for r in inc),
        baseline_published_bad=sum(not r["baseline_detected"] for r in inc),
        gate_published_bad=sum(not r["gate_detected"] for r in inc),
        clean_false_alarm=int(clean["gate_detected"]),
        clean_tests=f'{clean["tests_passed"]}/{clean["tests_total"]}',
    )
    out = dict(summary=summary, scenarios=rows)
    (ROOT / "reports" / "p2_quality_gate.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
