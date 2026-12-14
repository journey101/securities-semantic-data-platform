-- A팀 일 순입금: 입금 − 출금 (입금 정정 미반영)
SELECT CAST(txn_ts AS DATE) AS d,
       SUM(CASE txn_tp_cd WHEN '10' THEN txn_amt WHEN '20' THEN -txn_amt ELSE 0 END) AS v
FROM cash_txn
GROUP BY 1
