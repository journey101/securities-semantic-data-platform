select
    event_id,
    device_id,
    cust_no                          as customer_id,
    event_nm                         as event_name,
    cast(client_ts as timestamp)     as event_at_kst,
    cast(recv_ts as timestamp)       as received_at_kst,
    search_kwd                       as search_keyword,
    app_ver                          as app_version,
    cast(_ingested_at as timestamp)  as ingested_at
from {{ source('bronze', 'app_events') }}
