CREATE OR REPLACE VIEW securities.semantic.growth_funnel_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: '가입 주차 코호트별 14일 전환 퍼널(AARRR Activation). 첫 입금은 정정되지 않은 입금, 첫 거래는 유효 체결 기준.

  '
source: securities.consumption.mart_signup_funnel
fields:
- name: signup_week
  expr: signup_week
  display_name: 가입 주차
  comment: 고객 가입 주차(월요일 시작). 가입 후 14일 관측이 끝난 코호트만 포함
  synonyms:
  - 코호트
  - 가입 코호트
  - 가입 주
measures:
- name: signups
  expr: SUM(signups)
  display_name: 가입자 수
  comment: 코호트 가입자 수(내부 테스트 계정 제외)
  synonyms:
  - 신규 가입자
  - 가입
- name: account_open_rate_14d
  expr: SUM(opened_14d) / SUM(signups)
  display_name: 14일 계좌개설 전환율
  comment: 가입 후 14일 안에 계좌를 개설한 고객 비율
  synonyms:
  - 계좌개설률
  - 개설 전환율
- name: funding_rate_14d
  expr: SUM(funded_14d) / SUM(signups)
  display_name: 14일 첫 입금 전환율
  comment: 가입 후 14일 안에 정정되지 않은 첫 입금이 있는 고객 비율
  synonyms:
  - 입금 전환율
  - 첫 입금률
- name: first_trade_rate_14d
  expr: SUM(traded_14d) / SUM(signups)
  display_name: 14일 첫 거래 전환율
  comment: 가입 후 14일 안에 유효 체결(취소 제외)이 있는 고객 비율. 주문 제출이 아니라 체결 기준
  synonyms:
  - 첫 거래 전환율
  - 거래 전환율
  - 액티베이션
$$;
