-- 소비 마트: 일·거래소·세션별 거래 현황(대시보드·리포트용). 내부 테스트 계정 제외.
-- 고객 수는 이 grain에서만 유효하며, 다른 grain의 고객 수는 Semantic Layer(metric view)에서 계산한다.
select
    trade_date,
    venue_cd,
    market,
    session_cd,
    currency,
    sum(amount_krw)              as trade_value_krw,
    count(*)                     as exec_count,
    count(distinct customer_id)  as trading_customers
from {{ ref('fct_execution') }}
where not is_internal
group by all
