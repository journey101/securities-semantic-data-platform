select
    t.txn_id,
    t.acnt_no                         as account_id,
    cast(t.txn_ts as timestamp)       as txn_at_kst,
    m.code_std                        as txn_type,
    t.crncy_cd                        as currency,
    cast(t.txn_amt as decimal(18, 2)) as amount,
    t.ref_txn_id,
    cast(t._ingested_at as timestamp) as ingested_at
from {{ source('bronze', 'cash_txn') }} t
left join {{ ref('code_map') }} m on m.code_domain = 'txn_tp_cd' and m.code_value = t.txn_tp_cd
