-- 정합성: 소비 마트 거래대금 합계 = 표준 마트(내부 계정 제외) 합계
{{ config(meta={'rule_type': '정합성', 'description': '소비-표준 마트 대사'}) }}
select f.total_fact, m.total_mart
from (select sum(amount_krw) as total_fact from {{ ref('fct_execution') }} where not is_internal) f
cross join (select sum(trade_value_krw) as total_mart from {{ ref('mart_trading_daily') }}) m
where f.total_fact <> m.total_mart
