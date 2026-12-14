"""증권 계정계·거래·행동 합성 데이터 생성.

원천(Bronze) 테이블과 정답 지표(truth)를 함께 만든다.
원천에는 실제 증권 데이터에서 자주 생기는 의미 문제를 그대로 넣는다.
  1. 체결 정정·취소 레코드 (원 체결 + 취소 레코드)
  2. 미국주식 체결 시각은 KST로 저장 (현지 거래일과 KST 날짜가 다름, 서머타임 포함)
  3. 넥스트레이드 프리·애프터마켓, KRX 애프터마켓 거래
  4. 종목 티커 변경 (종목 마스터 이력)
  5. 환율 고시 시점 (체결 시점 직전 고시 매매기준율 적용)
  6. 다계좌 고객, 내부 테스트 계정
  7. 앱 이벤트 중복 전송·지연 도착
  8. 입금 정정(취소)
정답 지표는 생성 시점의 사실(어떤 체결이 유효한지, 현지 거래일 등)로 계산한다.
"""
from __future__ import annotations

import json
import shutil
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BRONZE = ROOT / "data" / "bronze"
TRUTH = ROOT / "data" / "truth"
SEED = 20261214
KST = ZoneInfo("Asia/Seoul")
ET = ZoneInfo("America/New_York")

START = date(2026, 10, 26)
END = date(2026, 11, 27)
US_HOLIDAYS = {date(2026, 11, 26)}  # Thanksgiving
US_HALF_DAYS = {date(2026, 11, 27): time(13, 0)}
TICKER_CHANGE = ("US012", "BLZR", "BLZX", date(2026, 11, 9))  # 현지 거래일 기준 적용

rng = np.random.default_rng(SEED)
_h = np.array([1, .5, .3, .2, .2, .4, 1.2, 3, 4.5, 6, 5, 4, 4.5, 4, 3.6, 3.4, 3, 3, 3.4, 4, 4.4, 4.2, 3.4, 2])
HOUR_P = _h / _h.sum()


def uid(prefix: str, n: int) -> str:
    return f"{prefix}{n:09d}"


def kr_days() -> list[date]:
    d, out = START, []
    while d <= END:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def us_days() -> list[date]:
    return [d for d in kr_days() if d not in US_HOLIDAYS]


def add_kr_bdays(d: date, n: int) -> date:
    while n > 0:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def add_us_bdays(d: date, n: int) -> date:
    while n > 0:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in US_HOLIDAYS:
            n -= 1
    return d


# ---------------------------------------------------------------- 마스터
def make_securities():
    rows = []
    dom_names = ["한빛", "새솔", "누리", "다온", "가람", "한결", "도담", "라온", "미르", "보람",
                 "세움", "아라", "윤슬", "이음", "채움", "타래", "푸름", "하람", "해솔", "온새"]
    dom_suffix = ["반도체", "바이오", "전자", "화학", "건설", "금융지주", "에너지", "소재", "로보틱스", "게임"]
    for i in range(60):
        market = "KOSPI" if i < 35 else "KOSDAQ"
        code = f"{(i * 1373 + 100003) % 900000 + 100000:06d}"
        rows.append(dict(security_id=f"KR{i:03d}", isu_cd=code,
                         isin=f"KR7{code}00{i % 10}", sec_nm=f"{dom_names[i % 20]}{dom_suffix[i % 10]}",
                         mkt_cd=market, crncy_cd="KRW", nxt_yn="Y" if i < 30 else "N",
                         base_prc=float(rng.choice([4500, 12000, 28000, 61000, 135000, 280000])),
                         valid_from="1900-01-01", valid_to="9999-12-31"))
    letters = "ABCDEFGHJKLMNPRSTVWXZ"
    for i in range(40):
        t = "".join(rng.choice(list(letters), size=4))
        if i == 12:
            t = TICKER_CHANGE[1]
        rows.append(dict(security_id=f"US{i:03d}", isu_cd=t, isin=f"US{i:04d}{t}0",
                         sec_nm=f"{t.title()} Holdings", mkt_cd="NASDAQ" if i % 3 else "NYSE",
                         crncy_cd="USD", nxt_yn="N",
                         base_prc=float(round(rng.uniform(12, 480), 2)),
                         valid_from="1900-01-01", valid_to="9999-12-31"))
    df = pd.DataFrame(rows)
    sid, old, new, eff = TICKER_CHANGE
    idx = df.index[df.security_id == sid][0]
    df.loc[idx, "valid_to"] = (eff - timedelta(days=1)).isoformat()
    newrow = df.loc[idx].copy()
    newrow["isu_cd"], newrow["isin"] = new, df.loc[idx, "isin"]
    newrow["sec_nm"] = f"{new.title()} Holdings"
    newrow["valid_from"], newrow["valid_to"] = eff.isoformat(), "9999-12-31"
    df = pd.concat([df, newrow.to_frame().T], ignore_index=True)
    return df


def make_fx():
    rows, rate = [], 1392.4
    d = START - timedelta(days=7)
    while d <= END + timedelta(days=5):
        if d.weekday() < 5:
            rate = round(rate + rng.normal(0, 4.2), 1)
            rows.append(dict(base_dt=d.strftime("%Y%m%d"), ntc_seq=1, crncy_cd="USD",
                             deal_bas_r=rate,
                             ntc_ts=datetime.combine(d, time(8, 30)).strftime("%Y-%m-%d %H:%M:%S")))
        d += timedelta(days=1)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 고객·계좌
def make_customers(n=4000):
    rows = []
    period_start = datetime.combine(START, time(0))
    for i in range(n):
        if i < 2900:
            signup = datetime(2026, 4, 1) + timedelta(seconds=int(rng.uniform(0, (period_start - datetime(2026, 4, 1)).total_seconds())))
        else:
            signup = period_start + timedelta(seconds=int(rng.uniform(0, (datetime.combine(END, time(23, 59)) - period_start).total_seconds())))
        rows.append(dict(cust_no=uid("C", i), cust_tp_cd="99" if i % 100 == 7 else "01",
                         birth_yr=int(rng.integers(1960, 2005)),
                         join_chnl_cd=str(rng.choice(["APP", "WEB", "PARTNER"], p=[.7, .2, .1])),
                         join_ts=signup.strftime("%Y-%m-%d %H:%M:%S")))
    return pd.DataFrame(rows)


def make_accounts(cust):
    rows, n = [], 0
    for c in cust.itertuples():
        signup = datetime.fromisoformat(c.join_ts)
        p_open = 0.92 if signup < datetime.combine(START, time(0)) else 0.78
        if rng.random() > p_open:
            continue
        k = int(rng.choice([1, 2, 3], p=[.68, .26, .06]))
        first = signup + timedelta(hours=float(rng.exponential(30)))
        for j, tp in enumerate(["01", "02", "03"][:k]):
            opened = first + timedelta(days=float(rng.uniform(0, 40))) if j else first
            if opened.date() > END:
                continue
            rows.append(dict(acnt_no=f"7{n:07d}-{tp}", cust_no=c.cust_no, acnt_tp_cd=tp,
                             open_ts=opened.strftime("%Y-%m-%d %H:%M:%S"), close_dt=None))
            n += 1
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 거래
def session_time(venue: str, d: date) -> tuple[str, datetime]:
    """세션과 현지 체결 시각."""
    def rand_between(a: time, b: time) -> datetime:
        s = datetime.combine(d, a)
        e = datetime.combine(d, b) - timedelta(seconds=10)  # 분할 체결 시간 여유
        return s + timedelta(seconds=float(rng.uniform(0, (e - s).total_seconds())))
    if venue == "KRX":
        if rng.random() < 0.88:
            return "REGULAR", rand_between(time(9, 0), time(15, 30))
        return "AFTER", rand_between(time(16, 0), time(20, 0))
    if venue == "NXT":
        u = rng.random()
        if u < 0.10:
            return "PRE", rand_between(time(8, 0), time(8, 50))
        if u < 0.72:
            return "REGULAR", rand_between(time(9, 0, 30), time(15, 20))
        return "AFTER", rand_between(time(15, 40), time(20, 0))
    close = US_HALF_DAYS.get(d, time(16, 0))
    u = rng.random()
    if u < 0.07:
        return "PRE", rand_between(time(4, 0), time(9, 30))
    if u < 0.93 or d in US_HALF_DAYS:
        return "REGULAR", rand_between(time(9, 30), close)
    return "AFTER", rand_between(time(16, 0), time(20, 0))


def make_trading(cust, acct, sec, fx):
    cust_type = dict(zip(cust.cust_no, cust.cust_tp_cd))
    sec_now = sec.drop_duplicates("security_id", keep="first").set_index("security_id")
    dom_ids = [s for s in sec_now.index if s.startswith("KR")]
    nxt_ids = [s for s in dom_ids if sec_now.loc[s, "nxt_yn"] == "Y"]
    us_ids = [s for s in sec_now.index if s.startswith("US")]
    fx_pub = [(datetime.strptime(r.ntc_ts, "%Y-%m-%d %H:%M:%S"), r.deal_bas_r) for r in fx.itertuples()]

    def fx_at(ts_kst: datetime) -> float:
        rate = None
        for pub, r in fx_pub:
            if pub <= ts_kst:
                rate = r
            else:
                break
        return rate

    primary = acct[acct.acnt_tp_cd == "01"].copy()
    primary["open_dt"] = pd.to_datetime(primary.open_ts)
    orders, execs, cash, truth_exec = [], [], [], []
    o_n = e_n = t_n = 0
    first_dep = {}
    # 입출금
    for a in acct.itertuples():
        opened = datetime.fromisoformat(a.open_ts)
        if rng.random() > 0.83:
            continue
        dep_ts = opened + timedelta(hours=float(rng.exponential(20)))
        n_dep = int(rng.integers(1, 5))
        for k in range(n_dep):
            ts = dep_ts + timedelta(days=float(rng.uniform(0, 45))) if k else dep_ts
            if ts.date() > END or ts.date() < START - timedelta(days=200):
                continue
            amt = float(rng.choice([300000, 500000, 1000000, 2000000, 5000000, 10000000]))
            cash.append(dict(txn_id=uid("T", t_n), acnt_no=a.acnt_no, txn_ts=ts.strftime("%Y-%m-%d %H:%M:%S"),
                             txn_tp_cd="10", crncy_cd="KRW", txn_amt=amt, ref_txn_id=None))
            dep_id = uid("T", t_n)
            t_n += 1
            reversed_ = rng.random() < 0.025
            if reversed_:
                rts = ts + timedelta(minutes=float(rng.uniform(5, 300)))
                cash.append(dict(txn_id=uid("T", t_n), acnt_no=a.acnt_no, txn_ts=rts.strftime("%Y-%m-%d %H:%M:%S"),
                                 txn_tp_cd="11", crncy_cd="KRW", txn_amt=amt, ref_txn_id=dep_id))
                t_n += 1
            elif a.cust_no not in first_dep or ts < first_dep[a.cust_no]:
                first_dep[a.cust_no] = ts
        if rng.random() < 0.35:
            ts = dep_ts + timedelta(days=float(rng.uniform(1, 60)))
            if START - timedelta(days=200) <= ts.date() <= END:
                cash.append(dict(txn_id=uid("T", t_n), acnt_no=a.acnt_no, txn_ts=ts.strftime("%Y-%m-%d %H:%M:%S"),
                                 txn_tp_cd="20", crncy_cd="KRW", txn_amt=float(rng.choice([100000, 300000, 1000000])),
                                 ref_txn_id=None))
                t_n += 1

    # 주문·체결: 고객별 거래 강도
    cust_acct = primary.groupby("cust_no").first()
    intensity = {c: float(rng.lognormal(-1.2, 0.9)) for c in cust_acct.index}
    first_trade = {}
    days_kr, days_us = kr_days(), us_days()
    for c, row in cust_acct.iterrows():
        if c not in first_dep:
            continue
        lam = intensity[c]
        start_ts = first_dep[c]
        for venue_group, days in (("DOM", days_kr), ("US", days_us)):
            lam_v = lam * (0.72 if venue_group == "DOM" else 0.28)
            for d in days:
                n = rng.poisson(lam_v)
                for _ in range(n):
                    if venue_group == "DOM":
                        sid = str(rng.choice(dom_ids))
                        venue = "NXT" if (sid in nxt_ids and rng.random() < 0.34) else "KRX"
                        sess, local_ts = session_time(venue, d)
                        kst_ts = local_ts
                        trade_dt = d
                        settle_dt = add_kr_bdays(d, 2)
                        crncy = "KRW"
                    else:
                        sid = str(rng.choice(us_ids))
                        venue = "US"
                        sess, local_ts = session_time("US", d)
                        kst_ts = local_ts.replace(tzinfo=ET).astimezone(KST).replace(tzinfo=None)
                        trade_dt = d
                        settle_dt = add_us_bdays(d, 1)
                        crncy = "USD"
                    if kst_ts < start_ts:
                        continue
                    base = float(sec_now.loc[sid, "base_prc"])
                    prc = base * float(rng.lognormal(0, 0.03))
                    prc = round(prc, 2) if crncy == "USD" else float(int(prc / 5) * 5)
                    qty = int(max(1, rng.lognormal(2.2 if crncy == "KRW" else 1.4, 1.0)))
                    if crncy == "KRW" and prc > 100000:
                        qty = max(1, qty // 5)
                    side = str(rng.choice(["1", "2"], p=[.46, .54]))
                    if sid == TICKER_CHANGE[0]:
                        isu = TICKER_CHANGE[1] if trade_dt < TICKER_CHANGE[3] else TICKER_CHANGE[2]
                    else:
                        isu = sec_now.loc[sid, "isu_cd"]
                    ord_ts = kst_ts - timedelta(seconds=float(rng.uniform(0.2, 90)))
                    o_id = uid("O", o_n); o_n += 1
                    orders.append(dict(ord_no=o_id, acnt_no=row.acnt_no, isu_cd=isu, sell_buy_cd=side,
                                       ord_qty=qty, ord_prc=prc, ord_ts=ord_ts.strftime("%Y-%m-%d %H:%M:%S"),
                                       ord_rte_cd="SOR" if venue_group == "DOM" else "US", ord_stat_cd="FILLED"))
                    parts = [qty] if qty < 4 or rng.random() < .7 else [qty // 2, qty - qty // 2]
                    t_off = 0.0
                    for p in parts:
                        t_off += float(rng.uniform(0, 3))
                        ets = kst_ts + timedelta(seconds=t_off)
                        e_id = uid("E", e_n); e_n += 1
                        execs.append(dict(exec_no=e_id, ord_no=o_id, acnt_no=row.acnt_no, isu_cd=isu,
                                          sell_buy_cd=side, exec_qty=p, exec_prc=prc, crncy_cd=crncy,
                                          exch_cd=venue, exec_dt=ets.strftime("%Y%m%d"),
                                          exec_tm=ets.strftime("%H%M%S") + f"{int(ets.microsecond / 1000):03d}",
                                          exec_stat_cd="1", ref_exec_no=None))
                        cancelled = rng.random() < 0.012
                        amt_local = p * prc
                        if cancelled:
                            cts = ets + timedelta(minutes=float(rng.uniform(1, 40)))
                            execs.append(dict(exec_no=uid("E", e_n), ord_no=o_id, acnt_no=row.acnt_no, isu_cd=isu,
                                              sell_buy_cd=side, exec_qty=p, exec_prc=prc, crncy_cd=crncy,
                                              exch_cd=venue, exec_dt=cts.strftime("%Y%m%d"),
                                              exec_tm=cts.strftime("%H%M%S") + "000",
                                              exec_stat_cd="2", ref_exec_no=e_id))
                            e_n += 1
                        else:
                            cash.append(dict(txn_id=uid("T", t_n), acnt_no=row.acnt_no,
                                             txn_ts=datetime.combine(settle_dt, time(6, 0)).strftime("%Y-%m-%d %H:%M:%S"),
                                             txn_tp_cd="40" if side == "1" else "30", crncy_cd=crncy,
                                             txn_amt=round(amt_local, 2), ref_txn_id=e_id))
                            t_n += 1
                        rate = 1.0 if crncy == "KRW" else fx_at(ets)
                        truth_exec.append(dict(exec_no=e_id, cust_no=c, valid=not cancelled,
                                               internal=cust_type[c] == "99", trade_dt=trade_dt.isoformat(),
                                               venue=venue, session=sess, crncy=crncy,
                                               amt_krw=round(amt_local * rate, 2), settle_dt=settle_dt.isoformat(),
                                               amt_local=round(amt_local, 2), kst_ts=ets))
                        if not cancelled and (c not in first_trade or ets < first_trade[c]):
                            first_trade[c] = ets
    # 미체결 취소 주문 (주문은 있으나 체결 없음)
    for c, row in cust_acct.iterrows():
        if c in first_dep and rng.random() < 0.22:
            ts = first_dep[c] + timedelta(hours=float(rng.uniform(0.5, 30)))
            if START <= ts.date() <= END:
                orders.append(dict(ord_no=uid("O", o_n), acnt_no=row.acnt_no, isu_cd=sec_now.loc[str(rng.choice(dom_ids)), "isu_cd"],
                                   sell_buy_cd="2", ord_qty=10, ord_prc=10000.0, ord_ts=ts.strftime("%Y-%m-%d %H:%M:%S"),
                                   ord_rte_cd="SOR", ord_stat_cd="CANCELLED"))
                o_n += 1
    return (pd.DataFrame(orders), pd.DataFrame(execs), pd.DataFrame(cash),
            pd.DataFrame(truth_exec), first_dep, first_trade)


# ---------------------------------------------------------------- 앱 행동 로그
def make_app_events(cust, acct, first_dep, first_trade):
    names = ["app_open", "home_view", "stock_detail_view", "content_view", "search", "order_form_view"]
    probs = [.22, .22, .2, .16, .1, .1]
    signup = dict(zip(cust.cust_no, pd.to_datetime(cust.join_ts)))
    opened = acct.groupby("cust_no").open_ts.min()
    keywords = ["반도체", "배당", "미국 ETF", "환율", "실적 발표", "애프터마켓", "AI 해석", "공모주"]
    rows, truth = [], []
    days = []
    d = START
    while d <= END:
        days.append(d)
        d += timedelta(days=1)
    custs = cust.cust_no.tolist()
    act_p = {c: float(rng.beta(1.3, 3.5)) for c in custs}
    for d in days:
        weekend = d.weekday() >= 5
        for c in custs:
            if signup[c].date() > d:
                continue
            p = act_p[c] * (0.55 if weekend else 1.0)
            if rng.random() > p:
                continue
            n_sess = 1 + int(rng.poisson(0.6))
            for _ in range(n_sess):
                hour = int(rng.choice(24, p=HOUR_P))
                s = datetime.combine(d, time(hour)) + timedelta(seconds=float(rng.uniform(0, 3500)))
                for k in range(int(rng.integers(2, 7))):
                    ts = s + timedelta(seconds=k * float(rng.uniform(5, 60)))
                    ev = str(rng.choice(names, p=probs)) if k else "app_open"
                    eid = str(uuid.UUID(int=int(rng.integers(0, 2**63)) << 64 | int(rng.integers(0, 2**63))))
                    late = rng.random() < 0.02
                    recv = ts + (timedelta(hours=float(rng.uniform(2, 30))) if late else timedelta(seconds=float(rng.uniform(0.1, 4))))
                    kw = str(rng.choice(keywords)) if ev == "search" else None
                    r = dict(event_id=eid, device_id="D" + c[1:], cust_no=c, event_nm=ev,
                             client_ts=ts.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                             recv_ts=recv.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3], search_kwd=kw, app_ver="3.2.1")
                    rows.append(r)
                    truth.append(dict(event_id=eid, cust_no=c, client_ts=ts, internal=False))
                    if rng.random() < 0.03:  # 네트워크 재시도로 같은 이벤트 재전송
                        r2 = dict(r)
                        r2["recv_ts"] = (recv + timedelta(seconds=float(rng.uniform(1, 600)))).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
                        rows.append(r2)
    return pd.DataFrame(rows), pd.DataFrame(truth)


# ---------------------------------------------------------------- 정답 지표
def truth_metrics(cust, acct, cash, texec, tevents, first_dep, first_trade):
    internal = set(cust.cust_no[cust.cust_tp_cd == "99"])
    acct_cust = dict(zip(acct.acnt_no, acct.cust_no))
    out = {}
    v = texec[texec.valid & ~texec.internal]
    out["daily_trading"] = (v.groupby(["trade_dt", "venue", "session"])
                            .agg(trade_value_krw=("amt_krw", "sum"), exec_count=("exec_no", "count"),
                                 trading_customers=("cust_no", "nunique")).reset_index()
                            .round({"trade_value_krw": 2}).to_dict("records"))
    out["daily_total"] = (v.groupby("trade_dt").agg(trade_value_krw=("amt_krw", "sum"),
                                                    trading_customers=("cust_no", "nunique"))
                          .reset_index().round({"trade_value_krw": 2}).to_dict("records"))
    c = cash.copy()
    c["cust_no"] = c.acnt_no.map(acct_cust)
    c = c[~c.cust_no.isin(internal)]
    c["dt"] = c.txn_ts.str[:10]
    c = c[(c.dt >= START.isoformat()) & (c.dt <= END.isoformat())]
    sign = c.txn_tp_cd.map({"10": 1, "11": -1, "20": -1}).fillna(0)
    c["net"] = c.txn_amt * sign
    out["daily_net_deposit"] = (c.groupby("dt").net.sum().reset_index()
                                .rename(columns={"dt": "base_dt", "net": "net_deposit_krw"}).to_dict("records"))
    e = tevents[~tevents.cust_no.isin(internal)].copy()
    e["hour"] = e.client_ts.dt.strftime("%Y-%m-%d %H:00")
    out["hourly_active"] = (e.groupby("hour").cust_no.nunique().reset_index()
                            .rename(columns={"cust_no": "active_customers"}).to_dict("records"))
    # 가입 코호트 14일 전환
    cu = cust[(cust.cust_tp_cd == "01")].copy()
    cu["join_at"] = pd.to_datetime(cu.join_ts)
    cu = cu[(cu.join_at.dt.date >= START) & (cu.join_at.dt.date <= date(2026, 11, 13))]
    first_open = pd.to_datetime(acct.groupby("cust_no").open_ts.min())
    rows = []
    for r in cu.itertuples():
        lim = r.join_at + timedelta(days=14)
        op = first_open.get(r.cust_no)
        dp = first_dep.get(r.cust_no)
        tr = first_trade.get(r.cust_no)
        rows.append(dict(cohort_week=(r.join_at.date() - timedelta(days=r.join_at.weekday())).isoformat(),
                         opened=op is not None and op <= lim,
                         funded=dp is not None and dp <= lim,
                         traded=tr is not None and tr <= lim))
    f = pd.DataFrame(rows)
    g = f.groupby("cohort_week").agg(signups=("opened", "size"), opened=("opened", "sum"),
                                     funded=("funded", "sum"), traded=("traded", "sum")).reset_index()
    out["funnel"] = g.to_dict("records")
    settle = texec[texec.valid].groupby(["settle_dt", "crncy"]).amt_local.sum().round(2).reset_index()
    out["settlement"] = settle.to_dict("records")
    return out


def write_partitioned(df: pd.DataFrame, name: str, ts: pd.Series):
    """KST 날짜 파티션으로 저장. _ingested_at은 파티션 마지막 레코드 시각 + 70분(원천 배치 적재 시각)."""
    base = BRONZE / name
    if base.exists():
        shutil.rmtree(base)
    keys = ts.dt.strftime("%Y-%m-%d")
    for k, part in df.groupby(keys):
        p = base / f"dt={k}"
        p.mkdir(parents=True, exist_ok=True)
        part = part.copy()
        part["_ingested_at"] = (ts.loc[part.index].max() + pd.Timedelta(minutes=70)).strftime("%Y-%m-%d %H:%M:%S")
        part.to_parquet(p / "part-000.parquet", index=False)


def main():
    BRONZE.mkdir(parents=True, exist_ok=True)
    TRUTH.mkdir(parents=True, exist_ok=True)
    sec = make_securities()
    fx = make_fx()
    cust = make_customers()
    acct = make_accounts(cust)
    orders, execs, cash, texec, first_dep, first_trade = make_trading(cust, acct, sec, fx)
    events, tevents = make_app_events(cust, acct, first_dep, first_trade)

    sec.drop(columns=["base_prc"]).to_parquet(BRONZE / "sec_master_hist.parquet", index=False)
    fx.to_parquet(BRONZE / "fx_rate.parquet", index=False)
    cust.to_parquet(BRONZE / "customer.parquet", index=False)
    acct.to_parquet(BRONZE / "account.parquet", index=False)
    write_partitioned(orders, "orders", pd.to_datetime(orders.ord_ts))
    write_partitioned(execs, "executions", pd.to_datetime(execs.exec_dt + execs.exec_tm.str[:6], format="%Y%m%d%H%M%S"))
    write_partitioned(cash, "cash_txn", pd.to_datetime(cash.txn_ts))
    write_partitioned(events, "app_events", pd.to_datetime(events.recv_ts))

    truth = truth_metrics(cust, acct, cash, texec, tevents, first_dep, first_trade)
    (TRUTH / "truth_metrics.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1, default=str))
    stats = dict(customers=len(cust), internal_customers=int((cust.cust_tp_cd == "99").sum()),
                 accounts=len(acct), multi_account_customers=int((acct.groupby("cust_no").size() > 1).sum()),
                 orders=len(orders), executions=len(execs),
                 exec_cancel_rows=int((execs.exec_stat_cd == "2").sum()),
                 us_executions=int((execs.crncy_cd == "USD").sum()),
                 cash_txn=len(cash), app_events=len(events),
                 app_event_duplicates=len(events) - events.event_id.nunique(),
                 app_event_late=int((pd.to_datetime(events.recv_ts) - pd.to_datetime(events.client_ts) > pd.Timedelta(hours=1)).sum()),
                 securities=int(sec.security_id.nunique()), fx_days=len(fx),
                 period=f"{START}~{END}")
    (TRUTH / "data_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
