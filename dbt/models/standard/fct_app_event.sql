-- 앱 이벤트 사실 테이블(표준 마트). 재전송 중복은 event_id 기준 최초 수신 1건만 남기고,
-- 시간 귀속은 수신 시각이 아니라 발생 시각(client) 기준.
with ranked as (
    select e.*,
           row_number() over (partition by event_id order by received_at_kst) as rn
    from {{ ref('stg_app_events') }} e
)
select
    r.event_id,
    r.customer_id,
    coalesce(cu.is_internal, false) as is_internal,
    r.event_name,
    r.event_at_kst,
    date_trunc('hour', r.event_at_kst) as event_hour,
    r.received_at_kst,
    cast({{ dbt.datediff('r.event_at_kst', 'r.received_at_kst', 'minute') }} as integer) as arrival_delay_min,
    r.search_keyword,
    r.app_version
from ranked r
left join {{ ref('stg_customer') }} cu on cu.customer_id = r.customer_id
where r.rn = 1
