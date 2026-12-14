select
    o.ord_no                         as order_id,
    o.acnt_no                        as account_id,
    o.isu_cd                         as symbol,
    sb.code_std                      as side,
    cast(o.ord_qty as bigint)        as order_qty,
    cast(o.ord_prc as decimal(18, 4)) as order_price,
    cast(o.ord_ts as timestamp)      as ordered_at_kst,
    o.ord_rte_cd                     as route_cd,
    o.ord_stat_cd                    as order_status
from {{ source('bronze', 'orders') }} o
left join {{ ref('code_map') }} sb on sb.code_domain = 'sell_buy_cd' and sb.code_value = o.sell_buy_cd
