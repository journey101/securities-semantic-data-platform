"""프로젝트 1 평가: 지표 정확도(정답 대비)와 부서 간 정의 불일치.

- 정답: 생성기가 알고 있는 사실(유효 체결, 현지 거래일, 고시 환율 등)로 계산한 값 (data/truth)
- 기준선: 부서별로 원천을 직접 조회하던 쿼리 (baseline/*.sql)
- 개선: Semantic Layer(metric view YAML)를 컴파일해 표준 마트에서 조회한 값
"""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

from semantic_layer import compile_query, load_views

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-4  # 상대 오차 0.01% 이내면 일치


def run_baseline(con, name: str) -> pd.Series:
    df = con.sql((ROOT / "baseline" / f"{name}.sql").read_text()).df()
    key = df.columns[0]
    return df.set_index(key)["v"]


def compare(truth: pd.Series, got: pd.Series) -> dict:
    t = truth.astype(float)
    g = got.reindex(t.index).astype(float)
    rel = ((g - t).abs() / t.abs()).fillna(1.0)
    return dict(n=int(len(t)), match_rate=round(float((rel <= TOL).mean()), 4),
                mape=round(float(rel.mean()), 4), max_err=round(float(rel.max()), 4))


def main():
    truth = json.loads((ROOT / "data" / "truth" / "truth_metrics.json").read_text())
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    con.execute("SET TimeZone='Asia/Seoul'")
    base = duckdb.connect()
    base.execute((ROOT / "baseline" / "_views.sql").read_text().replace("{bronze}", str(ROOT / "data" / "bronze")))
    views = load_views()

    def mv(view, fields, measures):
        return con.sql(compile_query(views[view], fields, measures)).df()

    period = pd.to_datetime(sorted({r["trade_dt"] for r in truth["daily_total"]})).date
    res = {}

    # 1) 일 거래대금
    t = pd.DataFrame(truth["daily_total"]).assign(d=lambda x: pd.to_datetime(x.trade_dt).dt.date).set_index("d")
    s = mv("trading_metrics", ["trade_date"], ["trade_value_krw", "trading_customers"]).set_index("trade_date")
    s.index = pd.to_datetime(s.index).date
    a = run_baseline(base, "trade_value_by_team_a"); a.index = pd.to_datetime(a.index).date
    b = run_baseline(base, "trade_value_by_team_b"); b.index = pd.to_datetime(b.index).date
    res["trade_value_krw"] = dict(label="일 거래대금(원화)", baseline_a=compare(t.trade_value_krw, a),
                                  baseline_b=compare(t.trade_value_krw, b),
                                  semantic=compare(t.trade_value_krw, s.trade_value_krw),
                                  team_disagree_rate=round(float(((a.reindex(period) - b.reindex(period)).abs()
                                                                  / b.reindex(period).abs() > TOL).mean()), 4))
    res["chart_trade_value"] = dict(
        dates=[d.isoformat() for d in t.index],
        truth=[round(float(x) / 1e8, 3) for x in t.trade_value_krw],
        semantic=[round(float(x) / 1e8, 3) for x in s.trade_value_krw.reindex(t.index)],
        team_a=[round(float(x) / 1e8, 3) for x in a.reindex(t.index)],
        team_b=[round(float(x) / 1e8, 3) for x in b.reindex(t.index)])
    # 2) 일 거래 고객 수
    a = run_baseline(base, "trading_customers_by_team_a"); a.index = pd.to_datetime(a.index).date
    b = run_baseline(base, "trading_customers_by_team_b"); b.index = pd.to_datetime(b.index).date
    res["trading_customers"] = dict(label="일 거래 고객 수", baseline_a=compare(t.trading_customers, a),
                                    baseline_b=compare(t.trading_customers, b),
                                    semantic=compare(t.trading_customers, s.trading_customers),
                                    )
    # 3) 일 순입금
    t3 = pd.DataFrame(truth["daily_net_deposit"]).assign(d=lambda x: pd.to_datetime(x.base_dt).dt.date).set_index("d").net_deposit_krw
    s3 = mv("cash_metrics", ["base_date"], ["net_deposit_krw"]).set_index("base_date").net_deposit_krw
    s3.index = pd.to_datetime(s3.index).date
    a3 = run_baseline(base, "net_deposit_by_team_a"); a3.index = pd.to_datetime(a3.index).date
    res["net_deposit_krw"] = dict(label="일 순입금(원)", baseline_a=compare(t3, a3), semantic=compare(t3, s3))
    # 4) 시간대별 활성 고객 수
    t4 = pd.DataFrame(truth["hourly_active"]).assign(h=lambda x: pd.to_datetime(x.hour)).set_index("h").active_customers
    s4 = mv("app_activity_metrics", ["event_hour"], ["active_customers"]).set_index("event_hour").active_customers
    s4.index = pd.to_datetime(s4.index)
    a4 = run_baseline(base, "hourly_active_by_team_a"); a4.index = pd.to_datetime(a4.index)
    res["active_customers_hourly"] = dict(label="시간대별 활성 고객 수", baseline_a=compare(t4, a4), semantic=compare(t4, s4))
    # 5) 가입 코호트 14일 첫 거래 전환율
    f = pd.DataFrame(truth["funnel"]).assign(w=lambda x: pd.to_datetime(x.cohort_week).dt.date).set_index("w")
    t5 = f.traded / f.signups
    s5 = mv("growth_funnel_metrics", ["signup_week"], ["first_trade_rate_14d"]).set_index("signup_week").first_trade_rate_14d
    s5.index = pd.to_datetime(s5.index).date
    a5 = run_baseline(base, "first_trade_rate_by_team_a"); a5.index = pd.to_datetime(a5.index).date
    res["first_trade_rate_14d"] = dict(label="가입 코호트 14일 첫 거래 전환율", baseline_a=compare(t5, a5),
                                       semantic=compare(t5, s5),
                                       truth=[round(float(x), 4) for x in t5], baseline_values=[round(float(x), 4) for x in a5.reindex(t5.index)])
    # 소비 마트 ↔ 의미 계층 일치 (같은 정의에서 파생되었는지)
    m = con.sql("select trade_date, sum(trade_value_krw) v from consumption.mart_trading_daily group by 1").df().set_index("trade_date").v
    m.index = pd.to_datetime(m.index).date
    res["consumption_vs_semantic_trade_value"] = compare(s.trade_value_krw, m)

    # 원인별 영향(거래대금): 정답 대비 기준선 A 오차를 원인 하나씩 고친 쿼리로 분해하지 않고, 문제 건수로 제시
    issues = con.sql("""
        select
          (select count(*) from staging.stg_executions where exec_status = 'CANCEL') as cancel_rows,
          (select count(*) from standard.fct_execution where venue_cd = 'US'
              and trade_date <> cast(executed_at_kst as date)) as us_date_shift,
          (select count(*) from standard.fct_execution where session_cd <> 'REGULAR') as extended_session_execs,
          (select count(*) from standard.fct_execution where symbol <> (select d.symbol from standard.dim_security d
              where d.security_id = fct_execution.security_id and d.is_current)) as old_ticker_execs,
          (select count(*) from standard.fct_execution where is_internal) as internal_execs,
          (select count(distinct customer_id) from standard.dim_account where not is_first_account) as multi_account_customers
    """).df().iloc[0].to_dict()
    res["issue_counts"] = {k: int(v) for k, v in issues.items()}
    out = ROOT / "reports" / "p1_semantic_eval.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    for k, v in res.items():
        print(k, json.dumps(v, ensure_ascii=False, default=str)[:400])


if __name__ == "__main__":
    main()
