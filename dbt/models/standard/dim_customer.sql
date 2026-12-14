-- 고객 차원(표준 마트). 내부 테스트 계정 여부를 여기서 한 번만 정의한다.
select
    customer_id,
    customer_type,
    is_internal,
    birth_year,
    join_channel,
    joined_at,
    cast(date_trunc('week', joined_at) as date) as signup_week
from {{ ref('stg_customer') }}
