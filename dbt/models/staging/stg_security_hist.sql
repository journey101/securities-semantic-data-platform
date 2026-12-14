select
    security_id,
    isu_cd                         as symbol,
    isin,
    sec_nm                         as security_name,
    mkt_cd                         as market,
    crncy_cd                       as currency,
    nxt_yn = 'Y'                   as is_nxt_eligible,
    cast(valid_from as date)       as valid_from,
    cast(valid_to as date)         as valid_to
from {{ source('bronze', 'sec_master_hist') }}
