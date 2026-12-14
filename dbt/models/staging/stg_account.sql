select
    a.acnt_no                     as account_id,
    a.cust_no                     as customer_id,
    m.code_std                    as account_type,
    cast(a.open_ts as timestamp)  as opened_at,
    cast(a.close_dt as date)      as closed_date
from {{ source('bronze', 'account') }} a
left join {{ ref('code_map') }} m
  on m.code_domain = 'acnt_tp_cd' and m.code_value = a.acnt_tp_cd
