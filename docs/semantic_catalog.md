# 지표 카탈로그 (Semantic Layer)

이 문서는 metric view YAML과 dbt 메타데이터에서 자동 생성된다. 질문을 SQL로 바꿀 때 지표 정의·제외 조건·차원을 이 문서 기준으로 사용한다.

## app_activity_metrics

MTS 앱 활성 지표. 재전송 중복 제거, 발생 시각 기준 시간 귀속, 로그인 고객만, 내부 테스트 계정 제외.

- 원천: `securities.standard.fct_app_event`
- 공통 조건: `NOT is_internal AND customer_id IS NOT NULL`

| 측정값 | 표시명 | 정의(expr) | 동의어 |
|---|---|---|---|
| `active_customers` | 활성 고객 수 | `COUNT(DISTINCT customer_id)` | 활성 사용자, 액티브 유저, DAU, 접속 고객 수, 방문 고객 수 |
| `events` | 이벤트 수 | `COUNT(1)` | 이벤트 건수, 로그 수 |

| 필드 | 표시명 | 정의(expr) | 설명 |
|---|---|---|---|
| `event_hour` | 시간대 | `event_hour` | 이벤트 발생 시각(KST) 기준 1시간 버킷 |
| `event_date` | 일자 | `CAST(event_at_kst AS DATE)` | 이벤트 발생일(KST) |
| `event_name` | 이벤트 | `event_name` | app_open, home_view, stock_detail_view, content_view, search, order_form_view |

## cash_metrics

고객 자금 유입 지표. 순입금 = 입금 − 입금 정정(취소) − 출금. 매수·매도 결제는 제외, 내부 테스트 계정 제외.

- 원천: `securities.standard.fct_cash_movement`
- 공통 조건: `NOT is_internal AND txn_type IN ('DEPOSIT', 'DEPOSIT_REVERSAL', 'WITHDRAWAL')`

| 측정값 | 표시명 | 정의(expr) | 동의어 |
|---|---|---|---|
| `net_deposit_krw` | 순입금(원) | `SUM(net_deposit_amount)` | 순입금, 순유입, 자금 유입, 넷 디파짓 |
| `deposit_krw` | 입금액(원) | `SUM(CASE WHEN txn_type = 'DEPOSIT' THEN amount ELSE 0 END)` | 입금, 입금액 |
| `withdrawal_krw` | 출금액(원) | `SUM(CASE WHEN txn_type = 'WITHDRAWAL' THEN amount ELSE 0 END)` | 출금, 출금액 |

| 필드 | 표시명 | 정의(expr) | 설명 |
|---|---|---|---|
| `base_date` | 기준일 | `base_date` | 입출금 발생일(KST) |
| `txn_type` | 거래 유형 | `txn_type` | DEPOSIT(입금), DEPOSIT_REVERSAL(입금 정정), WITHDRAWAL(출금) |

## growth_funnel_metrics

가입 주차 코호트별 14일 전환 퍼널(AARRR Activation). 첫 입금은 정정되지 않은 입금, 첫 거래는 유효 체결 기준.

- 원천: `securities.consumption.mart_signup_funnel`
- 공통 조건: `None`

| 측정값 | 표시명 | 정의(expr) | 동의어 |
|---|---|---|---|
| `signups` | 가입자 수 | `SUM(signups)` | 신규 가입자, 가입 |
| `account_open_rate_14d` | 14일 계좌개설 전환율 | `SUM(opened_14d) / SUM(signups)` | 계좌개설률, 개설 전환율 |
| `funding_rate_14d` | 14일 첫 입금 전환율 | `SUM(funded_14d) / SUM(signups)` | 입금 전환율, 첫 입금률 |
| `first_trade_rate_14d` | 14일 첫 거래 전환율 | `SUM(traded_14d) / SUM(signups)` | 첫 거래 전환율, 거래 전환율, 액티베이션 |

| 필드 | 표시명 | 정의(expr) | 설명 |
|---|---|---|---|
| `signup_week` | 가입 주차 | `signup_week` | 고객 가입 주차(월요일 시작). 가입 후 14일 관측이 끝난 코호트만 포함 |

## trading_metrics

국내(KRX·넥스트레이드)·미국 주식 유효 체결 기준 거래 지표. 체결 취소 제외, 내부 테스트 계정 제외, 거래일은 거래소 현지 날짜, 원화 환산은 체결 시점 직전 고시 매매기준율.

- 원천: `securities.standard.fct_execution`
- 공통 조건: `NOT source.is_internal`

| 측정값 | 표시명 | 정의(expr) | 동의어 |
|---|---|---|---|
| `trade_value_krw` | 거래대금(원) | `SUM(source.amount_krw)` | 거래대금, 거래 금액, 체결 금액, 매매대금, 약정금액 |
| `exec_count` | 체결 건수 | `COUNT(1)` | 체결수, 거래 건수, 매매 건수 |
| `trading_customers` | 거래 고객 수 | `COUNT(DISTINCT source.customer_id)` | 거래 고객, 거래자 수, 매매 고객 수, 액티브 트레이더 |
| `avg_trade_value_krw` | 체결당 평균 거래대금(원) | `MEASURE(trade_value_krw) / MEASURE(exec_count)` | 평균 체결 금액, 건당 거래대금 |
| `overseas_share` | 해외주식 거래대금 비중 | `SUM(CASE WHEN source.currency = 'USD' THEN source.amount_krw ELSE 0 END) / SUM(source.amount_krw)` | 해외 비중, 미국주식 비중 |
| `extended_session_share` | 프리·애프터마켓 거래대금 비중 | `SUM(CASE WHEN source.session_cd <> 'REGULAR' THEN source.amount_krw ELSE 0 END) / SUM(source.amount_krw)` | 시간외 비중, 연장 거래 비중, 애프터마켓 비중 |

| 필드 | 표시명 | 정의(expr) | 설명 |
|---|---|---|---|
| `trade_date` | 거래일 | `source.trade_date` | 거래소 현지 거래일. 미국주식은 미국 동부 시간 기준 날짜(KST 날짜와 다름). |
| `trade_month` | 거래월 | `DATE_TRUNC('MONTH', source.trade_date)` | 현지 거래일 기준 월 |
| `venue` | 거래소 | `source.venue_cd` | KRX(한국거래소), NXT(넥스트레이드), US(미국 거래소) |
| `session` | 거래 세션 | `source.session_cd` | PRE(프리마켓), REGULAR(정규장·메인마켓), AFTER(애프터마켓) |
| `listing_market` | 상장 시장 | `source.market` | KOSPI, KOSDAQ, NASDAQ, NYSE |
| `currency` | 거래 통화 | `source.currency` | KRW(국내주식), USD(미국주식) |
| `signup_week` | 가입 주차 | `customer.signup_week` | 고객 가입 주차(월요일 시작) |
