"""프로젝트 3 평가: 원천 컬럼 변경 영향도 분석의 정확도.

원천 컬럼 하나의 값을 바꿔(변경 주입) 다시 빌드한 뒤, 실제로 값이 바뀐 하위 컬럼을 정답으로 삼는다.
- 기준선: 테이블 단위 리니지(원천 테이블의 하위 모델 컬럼 전체를 영향 대상으로 판단)
- 개선: 컬럼 단위 리니지(투영 의존 + 행 선택 의존)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path

import duckdb
import pandas as pd

from lineage import build_lineage, impact, metric_impact, table_level_impact, transitive

ROOT = Path(__file__).resolve().parents[1]
BRONZE = ROOT / "data" / "bronze"
WORK = Path(tempfile.gettempdir()) / "securities_semantic_lineage_eval"
DBT = shutil.which("dbt", path=str(Path(sys.executable).parent)) or shutil.which("dbt") or "dbt"


def each_file(b: Path, table: str):
    p = b / f"{table}.parquet"
    return [p] if p.exists() else sorted((b / table).glob("*/*.parquet"))


def mutate(b: Path, table: str, fn):
    for p in each_file(b, table):
        df = pd.read_parquet(p)
        df = fn(df)
        df.to_parquet(p, index=False)


def first_n(mask, n):
    idx = mask[mask].index[:n]
    out = pd.Series(False, index=mask.index)
    out.loc[idx] = True
    return out


CHANGES = [
    ("bronze.executions.exec_prc", "executions", lambda d: d.assign(exec_prc=d.exec_prc * 1.01)),
    ("bronze.executions.exec_qty", "executions", lambda d: d.assign(exec_qty=d.exec_qty + 1)),
    ("bronze.executions.exec_tm", "executions", lambda d: d.assign(exec_tm=d.exec_tm.str[:2] + "59" + d.exec_tm.str[4:])),
    ("bronze.fx_rate.deal_bas_r", "fx_rate", lambda d: d.assign(deal_bas_r=d.deal_bas_r + 1)),
    ("bronze.cash_txn.txn_amt", "cash_txn", lambda d: d.assign(txn_amt=d.txn_amt * 1.01)),
    ("bronze.cash_txn.txn_tp_cd", "cash_txn", lambda d: d.assign(txn_tp_cd=d.txn_tp_cd.where(~first_n(d.txn_tp_cd == "20", 3), "10"))),
    ("bronze.customer.cust_tp_cd", "customer", lambda d: d.assign(cust_tp_cd=d.cust_tp_cd.where(d.index % 50 != 3, "99"))),
    ("bronze.customer.birth_yr", "customer", lambda d: d.assign(birth_yr=d.birth_yr + 1)),
    ("bronze.account.acnt_tp_cd", "account", lambda d: d.assign(acnt_tp_cd=d.acnt_tp_cd.replace({"02": "03", "03": "02"}))),
    ("bronze.sec_master_hist.sec_nm", "sec_master_hist", lambda d: d.assign(sec_nm=d.sec_nm + "_신규")),
    ("bronze.app_events.search_kwd", "app_events", lambda d: d.assign(search_kwd=d.search_kwd.where(d.search_kwd.isna(), "검색"))),
    ("bronze.app_events.client_ts", "app_events", lambda d: d.assign(client_ts=(pd.to_datetime(d.client_ts) + pd.Timedelta(minutes=37)).dt.strftime("%Y-%m-%d %H:%M:%S.%f").str[:-3])),
    ("bronze.orders.ord_prc", "orders", lambda d: d.assign(ord_prc=d.ord_prc * 1.01)),
]


def fingerprints(db: Path, tables: dict[str, list[str]]) -> dict[str, str]:
    con = duckdb.connect(str(db), read_only=True)
    con.execute("SET TimeZone='Asia/Seoul'")
    out = {}
    for t, cols in tables.items():
        if t.startswith(("bronze.", "reference.")):
            continue
        expr = ", ".join(f"sum(hash(\"{c}\"))::varchar || ':' || count(\"{c}\")" for c in cols)
        vals = con.execute(f"select {expr} from {t}").fetchall()[0]
        for c, v in zip(cols, vals):
            out[f"{t}.{c}"] = v
    return out


def build(b: Path, d: Path) -> Path:
    env = dict(os.environ, BRONZE_DIR=str(b), WAREHOUSE_PATH=str(d / "wh.duckdb"), DBT_PROFILES_DIR=str(ROOT / "dbt"))
    for cmd in ("seed", "run"):
        subprocess.run([str(DBT), cmd, "-q", "--target-path", str(d / "target")], cwd=ROOT / "dbt", env=env,
                       capture_output=True, text=True, check=True)
    return d / "wh.duckdb"


def prf(pred: set, truth: set) -> dict:
    tp = len(pred & truth)
    p = tp / len(pred) if pred else 1.0
    r = tp / len(truth) if truth else 1.0
    return dict(predicted=len(pred), true_positive=tp, precision=round(p, 4), recall=round(r, 4))


def main():
    direct, model_inputs, schema = build_lineage()
    closure = transitive(direct)
    tables = {t: schema[t] for t in model_inputs}
    if WORK.exists():
        shutil.rmtree(WORK)
    clean_dir = WORK / "clean"
    shutil.copytree(BRONZE, clean_dir / "bronze")
    base = fingerprints(build(clean_dir / "bronze", clean_dir), tables)
    rows = []
    agg = {"table": [0, 0, 0], "column": [0, 0, 0], "value_path": [0, 0, 0], "row_path": [0, 0, 0]}  # tp, predicted, truth
    vclosure = transitive(build_lineage.value_direct)
    for src_col, table, fn in CHANGES:
        d = WORK / src_col.split(".", 1)[1].replace(".", "__")
        shutil.copytree(BRONZE, d / "bronze")
        mutate(d / "bronze", table, fn)
        fp = fingerprints(build(d / "bronze", d), tables)
        truth = {k for k in base if fp.get(k) != base[k]}
        col_pred = set(impact(src_col, closure)) & set(base)
        tbl_pred = set(table_level_impact(f"bronze.{table}", model_inputs, schema)) & set(base)
        val_pred = set(impact(src_col, vclosure)) & col_pred
        row_pred = col_pred - val_pred
        r = dict(source_column=src_col, changed_columns=len(truth),
                 table_level=prf(tbl_pred, truth), column_level=prf(col_pred, truth),
                 value_path=prf(val_pred, truth), row_path=prf(row_pred, truth),
                 truth=sorted(truth), row_path_false_positive=sorted(row_pred - truth),
                 value_path_false_positive=sorted(val_pred - truth),
                 missed=sorted(truth - col_pred), metrics=metric_impact(sorted(col_pred)))
        rows.append(r)
        for k, pred in (("table", tbl_pred), ("column", col_pred), ("value_path", val_pred), ("row_path", row_pred)):
            agg[k][0] += len(pred & truth); agg[k][1] += len(pred); agg[k][2] += len(truth)
        print(json.dumps({k: r[k] for k in ("source_column", "changed_columns", "table_level", "column_level", "missed")}, ensure_ascii=False))
    summary = {k: dict(precision=round(v[0] / v[1], 4) if v[1] else None, recall=round(v[0] / v[2], 4), predicted=v[1], truth=v[2], true_positive=v[0])
               for k, v in agg.items()}
    out = dict(summary=summary, changes=rows)
    (ROOT / "reports" / "p3_lineage_eval.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
