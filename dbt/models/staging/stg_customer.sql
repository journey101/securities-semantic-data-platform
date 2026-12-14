select
    c.cust_no                                   as customer_id,
    m.code_std                                  as customer_type,
    coalesce(m.code_std = 'INTERNAL_TEST', false) as is_internal,
    cast(c.birth_yr as integer)                 as birth_year,
    c.join_chnl_cd                              as join_channel,
    cast(c.join_ts as timestamp)                as joined_at
from {{ source('bronze', 'customer') }} c
left join {{ ref('code_map') }} m
  on m.code_domain = 'cust_tp_cd' and m.code_value = c.cust_tp_cd
