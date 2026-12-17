"""Section 3 - execute sql/queries.sql against the cleaned bank table (SQLite) and
validate Query 4's risk score (AUC + churn by score decile). Outputs -> data/processed/sql_q*.csv
"""
import sqlite3
import pandas as pd
import numpy as np
from sklearn.metrics import roc_auc_score

bank = pd.read_csv("data/processed/bank_clean.csv")
con = sqlite3.connect(":memory:")
bank.to_sql("bank_customers", con, index=False)

# split into statements using sqlite's own parser (robust to ';' inside comments)
sql, stmts, buf = open("sql/queries.sql", encoding="utf-8").read(), [], ""
for line in sql.splitlines(keepends=True):
    buf += line
    if sqlite3.complete_statement(buf):
        stmts.append(buf); buf = ""
assert len(stmts) == 4, len(stmts)

pd.set_option("display.width", 200)
for i, s in enumerate(stmts, 1):
    df = pd.read_sql(s, con)
    df.to_csv(f"data/processed/sql_q{i}.csv", index=False)
    print(f"\n===== QUERY {i}: {len(df)} rows")
    print(df.head(12 if i != 4 else 8).to_string(index=False))

# ---- validate the Query 4 score on ALL customers (same formula, pandas) ----
f_age = pd.cut(bank.Age, [0, 30, 45, 60, 200], labels=[0, .3, 1, .5]).astype(float)
f_prod = np.select([bank.NumOfProducts >= 3, bank.NumOfProducts == 1], [1.0, 0.4], 0.0)
score = (.30 * f_age + .25 * f_prod + .20 * (1 - bank.IsActiveMember) + .15 * (bank.Geography == "Germany")
         + .05 * (bank.Gender == "Female") + .05 * (850 - bank.CreditScore) / 500)
q4 = pd.read_csv("data/processed/sql_q4.csv")
mine = score[bank.Exited == 0].sort_values(ascending=False).head(200).values
# atol 0.001: SQL ROUND is half-up, numpy is half-to-even
assert np.allclose(np.sort(q4.risk_score.values)[::-1], mine, atol=1e-3), "SQL and pandas scores disagree"
print("\nQ4 score AUC (all 10k):", round(roc_auc_score(bank.Exited, score), 3))
dec = pd.qcut(score.rank(method="first"), 10, labels=range(1, 11))
print("churn by score decile:", bank.groupby(dec, observed=True).Exited.mean().round(3).to_dict())
print("tier counts:", q4.risk_tier.value_counts().to_dict(), " score range:", q4.risk_score.min(), q4.risk_score.max())

# ---- tier calibration on ALL customers (mutually exclusive bands, same cut-offs as the SQL) ----
import json
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
tier = pd.cut(score, [-np.inf, .60, .65, .75, np.inf], right=False, labels=["Low", "Medium", "High", "Critical"])
cal = (bank.groupby(tier, observed=True).Exited.agg(customers="size", churn_rate="mean")
       .reindex(["Critical", "High", "Medium", "Low"]).reset_index().rename(columns={"index": "tier", "Exited": "tier"}))
cal.columns = ["tier", "customers", "churn_rate"]
cal["score_band"] = [">= 0.75", "0.65 - 0.75", "0.60 - 0.65", "< 0.60"]
cal = cal[["tier", "score_band", "customers", "churn_rate"]]
assert cal.customers.sum() == len(bank)
cal.to_csv("data/processed/sql_q4_calibration.csv", index=False)
print(cal.round(3).to_string(index=False))

# ---- is 0.815 just in-sample? stratified 70/30 holdout ----
F = np.c_[f_age, f_prod, 1 - bank.IsActiveMember, bank.Geography == "Germany", bank.Gender == "Female",
          (850 - bank.CreditScore) / 500].astype(float)
tr, te = train_test_split(np.arange(len(bank)), test_size=0.3, stratify=bank.Exited, random_state=42)
yte = bank.Exited.values[te]
lr = LogisticRegression(max_iter=1000).fit(F[tr], bank.Exited.values[tr])
val = {"auc_in_sample": roc_auc_score(bank.Exited, score),
       "auc_score_holdout": roc_auc_score(yte, score.values[te]),
       "auc_logit_same_features_holdout": roc_auc_score(yte, lr.predict_proba(F[te])[:, 1]),
       "top200_min_score": float(q4.risk_score.min())}
json.dump(val, open("data/processed/sql_q4_validation.json", "w"), indent=1)
print({k: round(v, 3) for k, v in val.items()})

# ---- portability check: same SQL on DuckDB (PostgreSQL-style engine), if installed ----
try:
    import duckdb
    dcon = duckdb.connect()
    dcon.register("bank_df", bank)
    dcon.execute("CREATE TABLE bank_customers AS SELECT * FROM bank_df")
    for i, s in enumerate(stmts, 1):
        d, ref = dcon.execute(s).df(), pd.read_csv(f"data/processed/sql_q{i}.csv")
        same_rows = d.shape == ref.shape
        if i == 4:  # compare the customer set, tiers and drivers; scores may differ by 0.001 (exact DECIMAL vs float rounding)
            m = d.merge(ref, on="CustomerId", suffixes=("_d", "_s"))
            same_rows &= len(m) == 200 and all((m[c + "_d"] == m[c + "_s"]).all() for c in
                                               ["risk_tier", "top_driver_1", "top_driver_2", "top_driver_3"]) \
                         and (m.risk_score_d - m.risk_score_s).abs().max() <= 0.0011
        print(f"DuckDB query {i}: {'identical to SQLite' if same_rows else 'DIFFERS - check'}")
except ImportError:
    print("DuckDB not installed - portability check skipped (pip install duckdb)")
