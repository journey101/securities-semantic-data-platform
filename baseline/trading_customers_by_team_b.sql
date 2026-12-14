-- B팀 일 거래 고객 수: 고객번호로 집계, 취소 레코드 제외, 체결일자(KST)
SELECT strptime(e.exec_dt, '%Y%m%d')::date AS d, COUNT(DISTINCT a.cust_no) AS v
FROM executions e JOIN account a ON a.acnt_no = e.acnt_no
WHERE e.exec_stat_cd = '1'
GROUP BY 1
