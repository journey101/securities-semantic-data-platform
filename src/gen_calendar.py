"""거래소 영업일·세션 기준 정보(seed) 생성.

세션 시간은 공개 자료 기준으로 작성한다.
- 넥스트레이드: 프리마켓 08:00~08:50, 메인마켓 09:00:30~15:20, 애프터마켓 15:40~20:00
- KRX: 정규장 09:00~15:30, 애프터마켓 16:00~20:00 (2026-09 도입)
- 미국: 프리마켓 04:00~09:30, 정규장 09:30~16:00, 애프터마켓 16:00~20:00 (현지 시각, ET)
"""
import csv
from datetime import date, timedelta
from pathlib import Path

SEEDS = Path(__file__).resolve().parents[1] / "dbt" / "seeds"
KR_HOLIDAYS = {date(2026, 10, 5), date(2026, 10, 9), date(2026, 12, 25), date(2026, 12, 31)}
US_HOLIDAYS = {date(2026, 11, 26), date(2026, 12, 25)}
US_EARLY_CLOSE = {date(2026, 11, 27): "13:00:00", date(2026, 12, 24): "13:00:00"}


def main():
    SEEDS.mkdir(parents=True, exist_ok=True)
    rows = []
    d = date(2026, 9, 1)
    while d <= date(2026, 12, 31):
        wk = d.weekday() < 5
        rows.append(dict(market_cd="KR", cal_date=d.isoformat(), is_open=wk and d not in KR_HOLIDAYS,
                         regular_close_local="15:30:00"))
        rows.append(dict(market_cd="US", cal_date=d.isoformat(), is_open=wk and d not in US_HOLIDAYS,
                         regular_close_local=US_EARLY_CLOSE.get(d, "16:00:00")))
        d += timedelta(days=1)
    with open(SEEDS / "market_calendar.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    sessions = [
        ("NXT", "PRE", "프리마켓", "08:00:00", "08:50:00", "Asia/Seoul", "KR", "2025-03-04"),
        ("NXT", "REGULAR", "메인마켓", "09:00:00", "15:20:00", "Asia/Seoul", "KR", "2025-03-04"),
        ("NXT", "AFTER", "애프터마켓", "15:40:00", "20:00:00", "Asia/Seoul", "KR", "2025-03-04"),
        ("KRX", "REGULAR", "정규장", "09:00:00", "15:30:00", "Asia/Seoul", "KR", "1900-01-01"),
        ("KRX", "AFTER", "애프터마켓", "16:00:00", "20:00:00", "Asia/Seoul", "KR", "2026-09-14"),
        ("US", "PRE", "프리마켓", "04:00:00", "09:30:00", "America/New_York", "US", "1900-01-01"),
        ("US", "REGULAR", "정규장", "09:30:00", "16:00:00", "America/New_York", "US", "1900-01-01"),
        ("US", "AFTER", "애프터마켓", "16:00:00", "20:00:00", "America/New_York", "US", "1900-01-01"),
    ]
    with open(SEEDS / "trading_session.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["venue_cd", "session_cd", "session_nm", "start_local", "end_local", "venue_tz", "market_cd", "effective_from"])
        w.writerows(sessions)

    codes = [
        ("exec_stat_cd", "1", "FILL", "체결"),
        ("exec_stat_cd", "2", "CANCEL", "체결 취소(정정)"),
        ("sell_buy_cd", "1", "SELL", "매도"),
        ("sell_buy_cd", "2", "BUY", "매수"),
        ("txn_tp_cd", "10", "DEPOSIT", "입금"),
        ("txn_tp_cd", "11", "DEPOSIT_REVERSAL", "입금 정정(취소)"),
        ("txn_tp_cd", "20", "WITHDRAWAL", "출금"),
        ("txn_tp_cd", "30", "BUY_SETTLEMENT", "매수 결제"),
        ("txn_tp_cd", "40", "SELL_SETTLEMENT", "매도 결제"),
        ("acnt_tp_cd", "01", "BROKERAGE", "종합위탁"),
        ("acnt_tp_cd", "02", "ISA", "ISA"),
        ("acnt_tp_cd", "03", "PENSION", "연금저축"),
        ("cust_tp_cd", "01", "INDIVIDUAL", "개인"),
        ("cust_tp_cd", "99", "INTERNAL_TEST", "내부 테스트"),
    ]
    with open(SEEDS / "code_map.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code_domain", "code_value", "code_std", "code_nm"])
        w.writerows(codes)


if __name__ == "__main__":
    main()
