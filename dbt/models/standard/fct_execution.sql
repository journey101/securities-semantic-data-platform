-- 체결 사실 테이블(표준 마트). grain: 유효 체결 1건.
-- 1) 취소된 원 체결과 취소 레코드를 함께 제외  2) 거래일은 거래소 현지 기준
-- 3) 세션은 거래소·현지 시각·적용 시작일 기준  4) 원화 환산은 체결 시점 직전 고시 매매기준율
-- 5) 결제일은 시장 영업일 기준 국내 T+2, 미국 T+1
with fills as (
    select * from {{ ref('stg_executions') }} where exec_status = 'FILL'
),
cancelled as (
    select distinct ref_exec_id from {{ ref('stg_executions') }} where exec_status = 'CANCEL'
),
valid as (
    select f.*
    from fills f
    where not exists (select 1 from cancelled c where c.ref_exec_id = f.exec_id)
),
localized as (
    select
        v.*,
        case when v.venue_cd = 'US'
             then {{ convert_tz('v.executed_at_kst', 'Asia/Seoul', 'America/New_York') }}
             else v.executed_at_kst end as executed_at_local,
        case when v.venue_cd = 'US' then 'US' else 'KR' end as market_cd
    from valid v
),
dated as (
    select l.*, cast(l.executed_at_local as date) as trade_date from localized l
),
open_days as (
    select market_cd, cal_date,
           row_number() over (partition by market_cd order by cal_date) as day_no
    from {{ ref('market_calendar') }}
    where is_open
)
select
    d.exec_id,
    d.order_id,
    d.account_id,
    a.customer_id,
    cu.is_internal,
    s.security_id,
    s.symbol,
    s.market,
    d.venue_cd,
    ts.session_cd,
    d.trade_date,
    d.executed_at_kst,
    d.executed_at_local,
    d.side,
    d.qty,
    d.price,
    d.currency,
    cast(d.qty * d.price as decimal(20, 2))                                   as amount_local,
    cast(case when d.currency = 'KRW' then 1 else fx.krw_rate end as decimal(12, 2)) as fx_rate,
    cast(d.qty * d.price * case when d.currency = 'KRW' then 1 else fx.krw_rate end as decimal(22, 2)) as amount_krw,
    sd.cal_date                                                              as settle_date
from dated d
join {{ ref('stg_account') }} a on a.account_id = d.account_id
join {{ ref('stg_customer') }} cu on cu.customer_id = a.customer_id
left join {{ ref('dim_security') }} s
  on s.symbol = d.symbol and d.trade_date between s.valid_from and s.valid_to
left join {{ ref('trading_session') }} ts
  on ts.venue_cd = d.venue_cd
 and d.trade_date >= ts.effective_from
 and cast(d.executed_at_local as time) >= ts.start_local
 and cast(d.executed_at_local as time) <  ts.end_local
left join {{ ref('stg_fx_rate') }} fx
  on fx.currency = d.currency
 and d.executed_at_kst >= fx.published_at
 and d.executed_at_kst <  coalesce(fx.next_published_at, timestamp '9999-12-31')
left join open_days td on td.market_cd = d.market_cd and td.cal_date = d.trade_date
left join open_days sd on sd.market_cd = d.market_cd
 and sd.day_no = td.day_no + case when d.market_cd = 'US' then 1 else 2 end
