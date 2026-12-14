-- A팀 가입 코호트 14일 첫 거래 전환율: 첫 주문(미체결·취소 포함) 기준
WITH c AS (
  SELECT cust_no, CAST(join_ts AS TIMESTAMP) AS joined_at,
         CAST(date_trunc('week', CAST(join_ts AS TIMESTAMP)) AS DATE) AS w
  FROM customer
  WHERE CAST(join_ts AS DATE) BETWEEN DATE '2026-10-26' AND DATE '2026-11-13'
), o AS (
  SELECT a.cust_no, MIN(CAST(o.ord_ts AS TIMESTAMP)) AS first_order_at
  FROM orders o JOIN account a ON a.acnt_no = o.acnt_no GROUP BY 1
)
SELECT c.w AS w, COUNT(CASE WHEN o.first_order_at <= c.joined_at + INTERVAL 14 DAY THEN 1 END) * 1.0 / COUNT(*) AS v
FROM c LEFT JOIN o ON o.cust_no = c.cust_no
GROUP BY 1
