-- A팀 시간대별 활성 고객 수: 수신 시각 기준
SELECT date_trunc('hour', CAST(recv_ts AS TIMESTAMP)) AS h, COUNT(DISTINCT cust_no) AS v
FROM app_events
GROUP BY 1
