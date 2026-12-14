select
    a.account_id,
    a.customer_id,
    a.account_type,
    a.opened_at,
    a.closed_date,
    row_number() over (partition by a.customer_id order by a.opened_at, a.account_id) = 1 as is_first_account
from {{ ref('stg_account') }} a
