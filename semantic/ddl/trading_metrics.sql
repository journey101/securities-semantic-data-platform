CREATE OR REPLACE VIEW securities.semantic.trading_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: '국내(KRX·넥스트레이드)·미국 주식 유효 체결 기준 거래 지표. 체결 취소 제외, 내부 테스트 계정 제외, 거래일은 거래소 현지
  날짜, 원화 환산은 체결 시점 직전 고시 매매기준율.

  '
source: securities.standard.fct_execution
filter: NOT source.is_internal
joins:
- name: customer
  source: securities.standard.dim_customer
  true: source.customer_id = customer.customer_id
fields:
- name: trade_date
  expr: source.trade_date
  display_name: 거래일
  comment: 거래소 현지 거래일. 미국주식은 미국 동부 시간 기준 날짜(KST 날짜와 다름).
  synonyms:
  - 일자
  - 날짜
  - 거래 일자
  - 영업일
- name: trade_month
  expr: DATE_TRUNC('MONTH', source.trade_date)
  display_name: 거래월
  comment: 현지 거래일 기준 월
  synonyms:
  - 월
  - 월별
- name: venue
  expr: source.venue_cd
  display_name: 거래소
  comment: KRX(한국거래소), NXT(넥스트레이드), US(미국 거래소)
  synonyms:
  - 시장
  - 거래 시장
  - 체결 거래소
  - 대체거래소
- name: session
  expr: source.session_cd
  display_name: 거래 세션
  comment: PRE(프리마켓), REGULAR(정규장·메인마켓), AFTER(애프터마켓)
  synonyms:
  - 장구분
  - 프리마켓
  - 애프터마켓
  - 정규장
  - 시간외
- name: listing_market
  expr: source.market
  display_name: 상장 시장
  comment: KOSPI, KOSDAQ, NASDAQ, NYSE
  synonyms:
  - 코스피
  - 코스닥
  - 나스닥
  - 뉴욕증권거래소
- name: currency
  expr: source.currency
  display_name: 거래 통화
  comment: KRW(국내주식), USD(미국주식)
  synonyms:
  - 통화
  - 원화
  - 달러
  - 해외주식
  - 국내주식
- name: signup_week
  expr: customer.signup_week
  display_name: 가입 주차
  comment: 고객 가입 주차(월요일 시작)
  synonyms:
  - 가입 코호트
  - 코호트
measures:
- name: trade_value_krw
  expr: SUM(source.amount_krw)
  display_name: 거래대금(원)
  comment: 유효 체결 금액의 원화 환산 합계.
  synonyms:
  - 거래대금
  - 거래 금액
  - 체결 금액
  - 매매대금
  - 약정금액
- name: exec_count
  expr: COUNT(1)
  display_name: 체결 건수
  comment: 유효 체결 건수(분할 체결은 각각 1건)
  synonyms:
  - 체결수
  - 거래 건수
  - 매매 건수
- name: trading_customers
  expr: COUNT(DISTINCT source.customer_id)
  display_name: 거래 고객 수
  comment: 유효 체결이 1건 이상인 고객 수. 계좌가 아니라 고객 단위로 센다.
  synonyms:
  - 거래 고객
  - 거래자 수
  - 매매 고객 수
  - 액티브 트레이더
- name: avg_trade_value_krw
  expr: MEASURE(trade_value_krw) / MEASURE(exec_count)
  display_name: 체결당 평균 거래대금(원)
  comment: 거래대금 ÷ 체결 건수
  synonyms:
  - 평균 체결 금액
  - 건당 거래대금
- name: overseas_share
  expr: SUM(CASE WHEN source.currency = 'USD' THEN source.amount_krw ELSE 0 END) /
    SUM(source.amount_krw)
  display_name: 해외주식 거래대금 비중
  comment: 미국주식 거래대금 ÷ 전체 거래대금
  synonyms:
  - 해외 비중
  - 미국주식 비중
- name: extended_session_share
  expr: SUM(CASE WHEN source.session_cd <> 'REGULAR' THEN source.amount_krw ELSE 0
    END) / SUM(source.amount_krw)
  display_name: 프리·애프터마켓 거래대금 비중
  comment: 정규장 외 세션 거래대금 ÷ 전체 거래대금
  synonyms:
  - 시간외 비중
  - 연장 거래 비중
  - 애프터마켓 비중
$$;
