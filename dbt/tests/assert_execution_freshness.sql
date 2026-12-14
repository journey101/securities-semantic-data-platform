-- 적시성(SLA): 배치 기준 시각(as_of)까지 시장별 직전 영업일 정규장 마감 30분 전까지의 체결이 적재되어 있어야 한다.
-- 미국은 조기 폐장일(예: 추수감사절 다음 날 13:00 ET)을 시장 달력의 마감 시각으로 반영한다.
{{ config(meta={'rule_type': '적시성', 'description': '시장별 직전 영업일 체결 적재 완료 여부'}) }}
with expected as (
    select c.market_cd, c.cal_date as expected_date,
           cast(concat(cast(c.cal_date as varchar), ' ', cast(c.regular_close_local as varchar)) as timestamp) - interval 30 minute as expected_until_local
    from {{ ref('market_calendar') }} c
    where c.is_open
      and c.cal_date = (select max(c2.cal_date) from {{ ref('market_calendar') }} c2
                        where c2.market_cd = c.market_cd and c2.is_open
                          and c2.cal_date < cast(timestamp '{{ var("as_of") }}' as date))
),
loaded as (
    select case when venue_cd = 'US' then 'US' else 'KR' end as market_cd,
           max(case when venue_cd = 'US'
                    then {{ convert_tz('executed_at_kst', 'Asia/Seoul', 'America/New_York') }}
                    else executed_at_kst end) as loaded_until_local
    from {{ ref('stg_executions') }}
    where ingested_at <= timestamp '{{ var("as_of") }}'
    group by 1
)
select e.market_cd, e.expected_date, e.expected_until_local, l.loaded_until_local
from expected e
left join loaded l on l.market_cd = e.market_cd
where l.loaded_until_local is null or l.loaded_until_local < e.expected_until_local
