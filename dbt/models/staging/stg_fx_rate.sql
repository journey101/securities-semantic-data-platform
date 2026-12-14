-- 매매기준율 고시 이력을 유효 구간(published_at ~ next_published_at)으로 변환
select
    crncy_cd                                    as currency,
    {{ parse_yyyymmdd('base_dt') }}          as base_date,
    ntc_seq                                     as notice_seq,
    cast(deal_bas_r as decimal(12, 2))          as krw_rate,
    cast(ntc_ts as timestamp)                   as published_at,
    lead(cast(ntc_ts as timestamp)) over (partition by crncy_cd order by ntc_ts) as next_published_at
from {{ source('bronze', 'fx_rate') }}
