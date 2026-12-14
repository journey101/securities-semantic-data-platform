-- B팀 일 거래대금: 취소 레코드(exec_stat_cd='2')만 제외, 체결일자(KST) 환율
SELECT strptime(e.exec_dt, '%Y%m%d')::date AS d,
       SUM(e.exec_qty * e.exec_prc * CASE WHEN e.crncy_cd = 'USD' THEN f.deal_bas_r ELSE 1 END) AS v
FROM executions e
LEFT JOIN fx_rate f ON f.base_dt = e.exec_dt
WHERE e.exec_stat_cd = '1'
GROUP BY 1
