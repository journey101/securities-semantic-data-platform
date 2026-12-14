-- A팀 일 거래 고객 수: 계좌 수로 집계, 체결일자(KST)
SELECT strptime(exec_dt, '%Y%m%d')::date AS d, COUNT(DISTINCT acnt_no) AS v
FROM executions
GROUP BY 1
