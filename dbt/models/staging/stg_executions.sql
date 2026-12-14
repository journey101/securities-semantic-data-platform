select
    e.exec_no                                   as exec_id,
    e.ord_no                                    as order_id,
    e.acnt_no                                   as account_id,
    e.isu_cd                                    as symbol,
    sb.code_std                                 as side,
    cast(e.exec_qty as bigint)                  as qty,
    cast(e.exec_prc as decimal(18, 4))          as price,
    e.crncy_cd                                  as currency,
    e.exch_cd                                   as venue_cd,
    {{ parse_dt_tm('e.exec_dt', 'e.exec_tm') }} as executed_at_kst,
    st.code_std                                 as exec_status,
    e.ref_exec_no                               as ref_exec_id,
    cast(e._ingested_at as timestamp)           as ingested_at
from {{ source('bronze', 'executions') }} e
left join {{ ref('code_map') }} sb on sb.code_domain = 'sell_buy_cd' and sb.code_value = e.sell_buy_cd
left join {{ ref('code_map') }} st on st.code_domain = 'exec_stat_cd' and st.code_value = e.exec_stat_cd
