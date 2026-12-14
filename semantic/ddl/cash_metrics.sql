CREATE OR REPLACE VIEW securities.semantic.cash_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: '고객 자금 유입 지표. 순입금 = 입금 − 입금 정정(취소) − 출금. 매수·매도 결제는 제외, 내부 테스트 계정 제외.

  '
source: securities.standard.fct_cash_movement
filter: NOT is_internal AND txn_type IN ('DEPOSIT', 'DEPOSIT_REVERSAL', 'WITHDRAWAL')
fields:
- name: base_date
  expr: base_date
  display_name: 기준일
  comment: 입출금 발생일(KST)
  synonyms:
  - 일자
  - 날짜
- name: txn_type
  expr: txn_type
  display_name: 거래 유형
  comment: DEPOSIT(입금), DEPOSIT_REVERSAL(입금 정정), WITHDRAWAL(출금)
  synonyms:
  - 입출금 구분
measures:
- name: net_deposit_krw
  expr: SUM(net_deposit_amount)
  display_name: 순입금(원)
  comment: 입금 − 입금 정정 − 출금.
  synonyms:
  - 순입금
  - 순유입
  - 자금 유입
  - 넷 디파짓
- name: deposit_krw
  expr: SUM(CASE WHEN txn_type = 'DEPOSIT' THEN amount ELSE 0 END)
  display_name: 입금액(원)
  comment: 정정 전 입금 합계
  synonyms:
  - 입금
  - 입금액
- name: withdrawal_krw
  expr: SUM(CASE WHEN txn_type = 'WITHDRAWAL' THEN amount ELSE 0 END)
  display_name: 출금액(원)
  comment: 출금 합계
  synonyms:
  - 출금
  - 출금액
$$;
