-- 소비 마트: 시간 단위 앱 활성 고객(시간 배치, 증분).
-- 지연 도착 이벤트를 반영하기 위해 매 실행 시 최근 N시간(app_event_lookback_hours)을 다시 계산한다.
{{ config(materialized='incremental', unique_key='event_hour', incremental_strategy='delete+insert') }}
select
    event_hour,
    count(distinct customer_id) as active_customers,
    count(*)                    as events
from {{ ref('fct_app_event') }}
where not is_internal
  and customer_id is not null
{% if is_incremental() %}
  and event_hour >= (select max(event_hour) from {{ this }}) - interval '{{ var("app_event_lookback_hours") }} hours'
{% endif %}
group by event_hour
