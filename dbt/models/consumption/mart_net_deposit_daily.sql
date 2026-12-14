-- 소비 마트: 일별 순입금(입금 − 입금 정정 − 출금). 결제 거래 제외, 내부 테스트 계정 제외.
select
    base_date,
    sum(net_deposit_amount)                                         as net_deposit_krw,
    sum(case when txn_type = 'DEPOSIT' then amount else 0 end)      as deposit_krw,
    sum(case when txn_type = 'WITHDRAWAL' then amount else 0 end)   as withdrawal_krw,
    count(distinct case when txn_type = 'DEPOSIT' then customer_id end) as depositing_customers
from {{ ref('fct_cash_movement') }}
where not is_internal
  and txn_type in ('DEPOSIT', 'DEPOSIT_REVERSAL', 'WITHDRAWAL')
group by base_date
