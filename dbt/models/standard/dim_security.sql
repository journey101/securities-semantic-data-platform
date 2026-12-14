-- 종목 차원(SCD Type 2). 티커가 바뀌어도 security_id는 유지되고, 거래일 기준 유효 행으로 조인한다.
select
    security_id,
    symbol,
    isin,
    security_name,
    market,
    currency,
    is_nxt_eligible,
    valid_from,
    valid_to,
    valid_to = date '9999-12-31' as is_current
from {{ ref('stg_security_hist') }}
