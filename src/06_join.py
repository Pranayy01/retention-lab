"""Section 1.4 - Cross-dataset synthesis: Dataset A (bank, churn labels) x Dataset B (card behaviour).

There is NO shared key. Strategy (see README: methodology):
  1. Bridge cell = Gender x AgeBand x IncomeQuintile
       A: EstimatedSalary quintile (within A)   B: annual card spend quintile (within B)
       Assumption: relative income rank ~ relative spend rank. Units never mixed (EUR vs USD).
       Geography is NOT usable: B is US-only, A is FR/DE/ES.
  2. Each A customer gets a random 'behavioural twin' from the genuine B cardholders in its cell
     (with replacement). Empty cell -> fallback to Gender x AgeBand (logged as match_level).
  3. Repeat R=100 times with different seeds; report mean effect and 95% band across draws.
  4. Decisive check: the same comparison WITHIN cells. Twins are random inside a cell, so any
     churner/non-churner gap that survives the join must come from the cell keys (age/gender/income),
     not from behaviour. This measures how much of the raw gap is just composition.
  5. Ground truth: BankChurners.csv, where real transaction behaviour and churn sit on the same row.
"""
import pandas as pd
import numpy as np
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score

R = 100
AGE_BINS, AGE_LAB = [17, 30, 45, 60, 120], ["18-30", "31-45", "46-60", "60+"]
FEATS = {"avg_txn": "Avg. transaction value (USD)", "txn_per_month": "Transactions per month",
         "merchant_diversity": "Merchant diversity index (0-1)", "fraud_exposure": "Fraud exposure (% of txns)",
         "online_share": "Online share of transactions"}

a = pd.read_csv("data/processed/bank_clean.csv")
b = pd.read_csv("data/processed/b_cardholders.csv")
n_b_all = len(b)
b = b[b.age >= 18].copy()  # A has no customers under 18
a["g"] = a.Gender.str[0]
a["age_band"] = pd.cut(a.Age, AGE_BINS, labels=AGE_LAB).astype(str)
b["g"] = b.gender
b["age_band"] = pd.cut(b.age, AGE_BINS, labels=AGE_LAB).astype(str)
a["inc_q"] = pd.qcut(a.EstimatedSalary, 5, labels=False) + 1
b["inc_q"] = pd.qcut(b.annual_spend, 5, labels=False) + 1
a["cell"] = a.g + "|" + a.age_band + "|" + a.inc_q.astype(str)
b["cell"] = b.g + "|" + b.age_band + "|" + b.inc_q.astype(str)
a["cell2"] = a.g + "|" + a.age_band
b["cell2"] = b.g + "|" + b.age_band

# ---------------- coverage ----------------
b_cells, b_cells2 = b.groupby("cell").size(), b.groupby("cell2").size()
a["match_level"] = np.where(a.cell.isin(b_cells.index), "full (gender+age+income)",
                    np.where(a.cell2.isin(b_cells2.index), "fallback (gender+age)", "unmatched"))
cov = a.match_level.value_counts(normalize=True)
thin = a.cell.map(b_cells).fillna(0)
print(f"B pool: {len(b)} of {n_b_all} genuine cardholders aged 18+; {b.cell.nunique()} of {a.cell.nunique()} A cells populated")
print("coverage:", cov.round(4).to_dict())
print("fallback cells:", a.loc[a.match_level.str.startswith("fallback"), "cell"].value_counts().to_dict())
print(f"A customers whose cell has <5 twins: {(thin < 5).mean():.1%}; median twins per cell for A customers: {thin.median():.0f}")

# ---------------- representativeness of the fully-enriched population ----------------
full = a.match_level.str.startswith("full")
rep = []
for col in ["Age", "CreditScore", "Balance", "EstimatedSalary", "Tenure", "NumOfProducts", "Exited", "IsActiveMember"]:
    x, y = a.loc[full, col], a[col]
    smd = (x.mean() - y.mean()) / y.std()  # standardised mean diff, enriched vs FULL population (|SMD|<0.1 = balanced)
    rep.append(dict(variable=col, enriched_mean=x.mean(), all_mean=y.mean(), std_mean_diff=smd))
for col in ["Geography", "Gender"]:
    share_e, share_a = a.loc[full, col].value_counts(normalize=True), a[col].value_counts(normalize=True)
    rep.append(dict(variable=col, enriched_mean=str(share_e.round(3).to_dict()), all_mean=str(share_a.round(3).to_dict()),
                    std_mean_diff=(share_e - share_a).abs().max()))  # max share gap in pp
rep = pd.DataFrame(rep)
rep.round(4).to_csv("data/processed/join_representativeness.csv", index=False)
print(rep.round(3).to_string(index=False))

# ---------------- R repeated twin draws ----------------
b_by_cell = {k: v.index.values for k, v in b.groupby("cell")}
b_by_cell2 = {k: v.index.values for k, v in b.groupby("cell2")}
key = np.where(full, a.cell, a.cell2)
pools = [b_by_cell[k] if f else b_by_cell2[k] for k, f in zip(key, full)]
churn = a.Exited.values.astype(bool)
rows = []
for r in range(R):
    rng = np.random.default_rng(r)
    twin = np.array([rng.choice(p) for p in pools])
    E = b.loc[twin, list(FEATS)].reset_index(drop=True)
    E["cellkey"] = key
    adj = E[list(FEATS)] - E.groupby("cellkey")[list(FEATS)].transform("mean")  # within-cell deviation
    for f in FEATS:
        raw_d = E.loc[churn, f].mean() - E.loc[~churn, f].mean()
        within_d = adj.loc[churn, f].mean() - adj.loc[~churn, f].mean()
        p = stats.mannwhitneyu(E.loc[churn, f], E.loc[~churn, f]).pvalue
        rows.append(dict(draw=r, feature=f, raw_diff=raw_d, within_cell_diff=within_d,
                         rel_diff=raw_d / E.loc[~churn, f].mean(), p=p))
    if r == 0:
        enriched0 = pd.concat([a[["CustomerId", "Exited", "match_level", "cell"]], E[list(FEATS)]], axis=1)
        enriched0.to_csv("data/processed/bank_enriched_draw0.csv", index=False)
res = pd.DataFrame(rows)
summ = res.groupby("feature").agg(
    raw_diff=("raw_diff", "mean"), raw_lo=("raw_diff", lambda s: s.quantile(.025)), raw_hi=("raw_diff", lambda s: s.quantile(.975)),
    rel_diff=("rel_diff", "mean"),
    within_diff=("within_cell_diff", "mean"), within_lo=("within_cell_diff", lambda s: s.quantile(.025)),
    within_hi=("within_cell_diff", lambda s: s.quantile(.975)),
    share_sig=("p", lambda s: (s < .05).mean()))
summ.round(5).to_csv("data/processed/join_feature_tests.csv")
print(summ.round(4).to_string())

# ---------------- does the join add predictive information? ----------------
X_keys = pd.get_dummies(a[["g", "age_band"]].astype(str)).assign(inc_q=a.inc_q).astype(float)
E0 = pd.read_csv("data/processed/bank_enriched_draw0.csv")[list(FEATS)]
lr = LogisticRegression(max_iter=2000)
auc_keys = cross_val_score(lr, X_keys, a.Exited, cv=5, scoring="roc_auc").mean()
auc_keys_b = cross_val_score(lr, pd.concat([X_keys, (E0 - E0.mean()) / E0.std()], axis=1), a.Exited, cv=5, scoring="roc_auc").mean()
print(f"AUC churn ~ join keys only: {auc_keys:.3f}; + joined B features: {auc_keys_b:.3f}")

# ---------------- ground truth: BankChurners ----------------
c = pd.read_csv("data/raw/BankChurners.csv")
c["churn"] = (c.Attrition_Flag == "Attrited Customer").astype(int)
c["avg_ticket"] = c.Total_Trans_Amt / c.Total_Trans_Ct
demo = pd.get_dummies(c[["Gender", "Income_Category"]]).assign(age=c.Customer_Age).astype(float)
behav = c[["Total_Trans_Ct", "Total_Trans_Amt", "avg_ticket", "Total_Ct_Chng_Q4_Q1", "Months_Inactive_12_mon"]]
behav = (behav - behav.mean()) / behav.std()
auc_demo = cross_val_score(lr, demo, c.churn, cv=5, scoring="roc_auc").mean()
auc_beh = cross_val_score(lr, behav, c.churn, cv=5, scoring="roc_auc").mean()
gt = c.groupby("churn")[["Total_Trans_Ct", "Total_Trans_Amt", "avg_ticket", "Total_Ct_Chng_Q4_Q1"]].median()
print(f"BankChurners AUC demographics (age, gender, income): {auc_demo:.3f}; transaction behaviour: {auc_beh:.3f}")
print(gt.round(2).to_string())
pd.DataFrame(dict(model=["join keys (A)", "join keys + joined B behaviour (A)",
                         "demographics (BankChurners)", "real transaction behaviour (BankChurners)"],
                  auc=[auc_keys, auc_keys_b, auc_demo, auc_beh])).round(3).to_csv("data/processed/join_auc.csv", index=False)

