-- 입출금·결제 사실 테이블(표준 마트). 순입금 부호를 여기서 한 번만 정의한다.
select
    t.txn_id,
    t.account_id,
    a.customer_id,
    cu.is_internal,
    t.txn_type,
    t.currency,
    t.txn_at_kst,
    cast(t.txn_at_kst as date) as base_date,
    t.amount,
    cast(case t.txn_type
           when 'DEPOSIT' then t.amount
           when 'DEPOSIT_REVERSAL' then -t.amount
           when 'WITHDRAWAL' then -t.amount
           else 0 end as decimal(18, 2)) as net_deposit_amount,
    t.ref_txn_id
from {{ ref('stg_cash_txn') }} t
join {{ ref('stg_account') }} a on a.account_id = t.account_id
join {{ ref('stg_customer') }} cu on cu.customer_id = a.customer_id
