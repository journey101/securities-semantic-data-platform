CREATE OR REPLACE VIEW securities.semantic.app_activity_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: 'MTS 앱 활성 지표. 재전송 중복 제거, 발생 시각 기준 시간 귀속, 로그인 고객만, 내부 테스트 계정 제외.

  '
source: securities.standard.fct_app_event
filter: NOT is_internal AND customer_id IS NOT NULL
fields:
- name: event_hour
  expr: event_hour
  display_name: 시간대
  comment: 이벤트 발생 시각(KST) 기준 1시간 버킷
  synonyms:
  - 시간
  - 시간별
  - 시각
- name: event_date
  expr: CAST(event_at_kst AS DATE)
  display_name: 일자
  comment: 이벤트 발생일(KST)
  synonyms:
  - 날짜
  - 일별
- name: event_name
  expr: event_name
  display_name: 이벤트
  comment: app_open, home_view, stock_detail_view, content_view, search, order_form_view
  synonyms:
  - 화면
  - 행동
measures:
- name: active_customers
  expr: COUNT(DISTINCT customer_id)
  display_name: 활성 고객 수
  comment: 해당 기간에 앱 이벤트가 1건 이상인 로그인 고객 수(DAU·HAU).
  synonyms:
  - 활성 사용자
  - 액티브 유저
  - DAU
  - 접속 고객 수
  - 방문 고객 수
- name: events
  expr: COUNT(1)
  display_name: 이벤트 수
  comment: 재전송 중복 제거 후 이벤트 수
  synonyms:
  - 이벤트 건수
  - 로그 수
$$;
