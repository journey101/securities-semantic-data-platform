-- A팀 일 거래대금: 체결 원장 전체 합계, 체결일자(KST), 현재 종목 마스터·최신 환율
SELECT strptime(e.exec_dt, '%Y%m%d')::date AS d,
       SUM(e.exec_qty * e.exec_prc * CASE WHEN e.crncy_cd = 'USD'
           THEN (SELECT deal_bas_r FROM fx_rate ORDER BY base_dt DESC LIMIT 1) ELSE 1 END) AS v
FROM executions e
JOIN sec_master_hist s ON s.isu_cd = e.isu_cd AND s.valid_to = '9999-12-31'
GROUP BY 1
