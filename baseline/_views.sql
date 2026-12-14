-- 기준선: 부서별 쿼리가 원천 사본을 직접 조회하는 환경 ({bronze}는 원천 경로)
CREATE OR REPLACE VIEW executions AS SELECT * FROM read_parquet('{bronze}/executions/*/*.parquet', hive_partitioning = true);
CREATE OR REPLACE VIEW orders AS SELECT * FROM read_parquet('{bronze}/orders/*/*.parquet', hive_partitioning = true);
CREATE OR REPLACE VIEW cash_txn AS SELECT * FROM read_parquet('{bronze}/cash_txn/*/*.parquet', hive_partitioning = true);
CREATE OR REPLACE VIEW app_events AS SELECT * FROM read_parquet('{bronze}/app_events/*/*.parquet', hive_partitioning = true);
CREATE OR REPLACE VIEW customer AS SELECT * FROM read_parquet('{bronze}/customer.parquet');
CREATE OR REPLACE VIEW account AS SELECT * FROM read_parquet('{bronze}/account.parquet');
CREATE OR REPLACE VIEW sec_master_hist AS SELECT * FROM read_parquet('{bronze}/sec_master_hist.parquet');
CREATE OR REPLACE VIEW fx_rate AS SELECT * FROM read_parquet('{bronze}/fx_rate.parquet');
