-- 정합성(대사): 결제일·통화별 유효 체결 금액 = 결제 원장(매수·매도 결제) 금액
-- 기간 시작 전 체결의 결제분은 비교 범위에서 제외
{{ config(meta={'rule_type': '정합성', 'description': '체결-결제 대사'}) }}
with exec_side as (
    select settle_date, currency, sum(amount_local) as exec_amount
    from {{ ref('fct_execution') }}
    group by 1, 2
),
ledger_side as (
    select base_date as settle_date, currency, sum(amount) as ledger_amount
    from {{ ref('fct_cash_movement') }}
    where txn_type in ('BUY_SETTLEMENT', 'SELL_SETTLEMENT')
    group by 1, 2
)
select coalesce(e.settle_date, l.settle_date) as settle_date,
       coalesce(e.currency, l.currency)       as currency,
       e.exec_amount, l.ledger_amount
from exec_side e
full outer join ledger_side l on l.settle_date = e.settle_date and l.currency = e.currency
where coalesce(e.exec_amount, 0) <> coalesce(l.ledger_amount, 0)
