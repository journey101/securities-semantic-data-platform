-- 소비 마트: 가입 주차 코호트별 14일 전환 퍼널(가입 → 계좌개설 → 첫 입금 → 첫 체결).
-- 첫 입금은 정정되지 않은 입금, 첫 거래는 주문이 아니라 유효 체결 기준.
with reversed as (
    select distinct ref_txn_id from {{ ref('fct_cash_movement') }} where txn_type = 'DEPOSIT_REVERSAL'
),
first_open as (
    select customer_id, min(opened_at) as first_opened_at from {{ ref('dim_account') }} group by customer_id
),
first_fund as (
    select m.customer_id, min(m.txn_at_kst) as first_funded_at
    from {{ ref('fct_cash_movement') }} m
    left join reversed r on r.ref_txn_id = m.txn_id
    where m.txn_type = 'DEPOSIT' and r.ref_txn_id is null
    group by m.customer_id
),
first_trade as (
    select customer_id, min(executed_at_kst) as first_traded_at from {{ ref('fct_execution') }} group by customer_id
),
cohort as (
    select c.customer_id, c.signup_week, c.joined_at, o.first_opened_at, f.first_funded_at, t.first_traded_at
    from {{ ref('dim_customer') }} c
    left join first_open o on o.customer_id = c.customer_id
    left join first_fund f on f.customer_id = c.customer_id
    left join first_trade t on t.customer_id = c.customer_id
    where not c.is_internal
      and cast(c.joined_at as date) between date '{{ var("period_start") }}'
                                        and date '{{ var("period_end") }}' - interval 14 day
)
select
    signup_week,
    count(*)                                                                    as signups,
    count(case when first_opened_at <= joined_at + interval 14 day then 1 end)  as opened_14d,
    count(case when first_funded_at <= joined_at + interval 14 day then 1 end)  as funded_14d,
    count(case when first_traded_at <= joined_at + interval 14 day then 1 end)  as traded_14d
from cohort
group by signup_week
