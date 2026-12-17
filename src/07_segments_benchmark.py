"""Section 2.1 segmentation (rule-based) + Section 2.2 telco benchmark.

Revenue assumption: EUR 350/yr for a retained customer, EUR 0 for a churned one.
  realised_loss_eur  = churned customers x 350   (the 'EUR value of churn' in the segment)
  forward_risk_eur   = retained customers x segment churn rate x 350
                       (next-year exposure if the segment's historical rate repeats)
"""
import pandas as pd
import numpy as np
from sklearn.tree import DecisionTreeClassifier

ARPU = 350
a = pd.read_csv("data/processed/bank_clean.csv")
enr = pd.read_csv("data/processed/bank_enriched_draw0.csv")[["CustomerId", "avg_txn", "txn_per_month",
                                                             "online_share", "fraud_exposure"]]
a = a.merge(enr, on="CustomerId", how="left")

# ---------- evidence for the rules: shallow tree (documented, not used to assign) ----------
X = pd.get_dummies(a[["Age", "NumOfProducts", "IsActiveMember", "Balance", "Geography", "Gender", "CreditScore",
                      "Tenure", "HasCrCard", "EstimatedSalary"]]).astype(float)
tree = DecisionTreeClassifier(max_depth=2, min_samples_leaf=200, random_state=0).fit(X, a.Exited)
imp = pd.Series(tree.feature_importances_, X.columns).sort_values(ascending=False)
print("tree split importance:", imp[imp > 0].round(3).to_dict())

# ---------- segments, assigned in priority order (mutually exclusive) ----------
a["segment"] = np.select(
    [a.NumOfProducts >= 3,
     (a.Age >= 46) & (a.IsActiveMember == 0),
     a.NumOfProducts == 1],
    ["S1 Over-sold (3+ products)", "S2 Dormant mid/late-life (46+, inactive)", "S3 Single-product"],
    "S4 Anchored two-product")
a[["CustomerId", "segment"]].to_csv("data/processed/bank_segments.csv", index=False)

seg = a.groupby("segment").agg(
    customers=("Exited", "size"), churned=("Exited", "sum"), churn_rate=("Exited", "mean"),
    age=("Age", "mean"), female=("Gender", lambda s: (s == "Female").mean()),
    germany=("Geography", lambda s: (s == "Germany").mean()), tenure=("Tenure", "mean"),
    balance=("Balance", "mean"), zero_balance=("has_zero_balance", "mean"), products=("NumOfProducts", "mean"),
    active=("IsActiveMember", "mean"), credit_card=("HasCrCard", "mean"), credit_score=("CreditScore", "mean"),
    salary=("EstimatedSalary", "mean"),
    j_avg_txn=("avg_txn", "mean"), j_txn_pm=("txn_per_month", "mean"), j_online=("online_share", "mean"))
seg["share_of_base"] = seg.customers / len(a)
seg["share_of_churn"] = seg.churned / a.Exited.sum()
seg["realised_loss_eur"] = seg.churned * ARPU
seg["forward_risk_eur"] = (seg.customers - seg.churned) * seg.churn_rate * ARPU
seg["risk_level"] = pd.cut(seg.churn_rate, [0, .1, .3, .6, 1], labels=["Low", "Moderate", "High", "Critical"])
seg.to_csv("data/processed/segments_profile.csv")
pd.set_option("display.width", 250)
print(seg.T.to_string())
print("total realised loss EUR", seg.realised_loss_eur.sum())


# =========================== 2.2 TELCO BENCHMARK ===========================
d = pd.read_csv("data/processed/telco_clean.csv")
addons = ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]
d["n_services"] = d.PhoneService + (d.MultipleLines == "Yes") + (d.InternetService != "No") + \
                  sum((d[c] == "Yes").astype(int) for c in addons)
d["tenure_years"] = (d.tenure // 12).clip(upper=5)  # 0..5 (5 = 5-6 yrs)
d[["customerID", "tenure", "tenure_years", "n_services", "Contract", "PaymentMethod", "Churn"]] \
    .to_csv("data/processed/telco_features.csv", index=False)
bench = {
    "telco_contract": d.groupby("Contract").Churn.agg(["size", "mean"]),
    "telco_tenure_years": d.groupby("tenure_years").Churn.agg(["size", "mean"]),
    "telco_services": d.groupby("n_services").Churn.agg(["size", "mean"]),
    "telco_payment": d.groupby("PaymentMethod").Churn.agg(["size", "mean"]),
    "telco_payment_x_contract": pd.crosstab(d.Contract, d.PaymentMethod.str.contains("automatic"),
                                            values=d.Churn, aggfunc="mean"),
    "bank_tenure_years": a.groupby("Tenure").Exited.agg(["size", "mean"]),
    "bank_products": a.groupby("NumOfProducts").Exited.agg(["size", "mean"]),
    "bank_activity_by_tenure": pd.crosstab(a.Tenure, a.IsActiveMember, values=a.Exited, aggfunc="mean"),
}
with open("data/processed/benchmark_tables.txt", "w") as fh:
    for k, v in bench.items():
        fh.write(f"== {k}\n{v.round(3).to_string()}\n\n")
from scipy.stats import spearmanr
print("telco tenure rho", round(spearmanr(d.tenure, d.Churn).statistic, 3),
      "| bank tenure rho", round(spearmanr(a.Tenure, a.Exited).statistic, 3))

