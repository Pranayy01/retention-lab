"""Export everything the interactive site shows into site/src/data/site-data.json.

Every number on the site is computed here from data/processed (or the raw BankChurners file),
so the website cannot drift from the analysis. Run after scripts 01-08.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

P = Path("data/processed")
OUT = Path("site/src/data/site-data.json")
REVENUE_PER_CUSTOMER = 350  # EUR per retained customer per year (assumption, see README)


def wilson(k, n, z=1.96):
    """95% Wilson interval for a proportion."""
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def rate_rows(df, col, label_map=None, order=None):
    g = df.groupby(col).churn.agg(["size", "sum"]).reset_index()
    if order is not None:
        g = g.set_index(col).reindex(order).dropna().reset_index()
    rows = []
    for _, r in g.iterrows():
        n, k = int(r["size"]), int(r["sum"])
        key = r[col]
        rows.append({"label": label_map.get(key, str(key)) if label_map else str(key),
                     "n": n, "churned": k, "rate": round(k / n, 4), "ci": wilson(k, n)})
    return rows


# ---------------------------------------------------------------- bank (Dataset A)
bank = pd.read_csv(P / "bank_clean.csv").merge(pd.read_csv(P / "bank_segments.csv"), on="CustomerId")
bank["churn"] = bank.Exited
bank["age_band"] = pd.cut(bank.Age, [17, 30, 45, 60, 200], labels=["18-30", "31-45", "46-60", "61+"]).astype(str)
bank["balance_band"] = pd.cut(bank.Balance, [-1, 0, 49_999.99, 149_999.99, np.inf],
                              labels=["Zero", "Under 50k", "50k-150k", "150k+"]).astype(str)
bank["products"] = bank.NumOfProducts.astype(int)
bank["seg"] = bank.segment.str[:2]

DIMS = {
    "geography": ["France", "Germany", "Spain"],
    "gender": ["Female", "Male"],
    "age": ["18-30", "31-45", "46-60", "61+"],
    "products": [1, 2, 3, 4],
    "active": [0, 1],
    "balance": ["Zero", "Under 50k", "50k-150k", "150k+"],
    "tenure": list(range(11)),
    "card": [0, 1],
    "segment": ["S1", "S2", "S3", "S4"],
}
src_cols = {"geography": "Geography", "gender": "Gender", "age": "age_band", "products": "products",
            "active": "IsActiveMember", "balance": "balance_band", "tenure": "Tenure", "card": "HasCrCard", "segment": "seg"}
idx = {d: {v: i for i, v in enumerate(vals)} for d, vals in DIMS.items()}
cube_df = bank.groupby([src_cols[d] for d in DIMS]).churn.agg(["size", "sum"]).reset_index()
cube = []
for r in cube_df.itertuples(index=False):
    vals = list(r)
    cube.append([idx[d][vals[i]] for i, d in enumerate(DIMS)] + [int(vals[-2]), int(vals[-1])])
assert sum(c[-2] for c in cube) == len(bank) == 10_000

seg = pd.read_csv(P / "segments_profile.csv")
segments = []
for r in seg.itertuples():
    sid = r.segment[:2]
    sub = bank[bank.seg == sid]
    retained = int((sub.churn == 0).sum())
    segments.append({
        "id": sid, "name": r.segment.split(" ", 1)[1], "customers": int(r.customers), "share": round(r.share_of_base, 4),
        "churned": int(r.churned), "retained": retained, "churnRate": round(r.churn_rate, 4),
        "churnCI": wilson(int(r.churned), int(r.customers)), "risk": r.risk_level,
        "age": round(r.age, 1), "female": round(r.female, 3), "germany": round(r.germany, 3), "tenure": round(r.tenure, 1),
        "balance": round(r.balance, 0), "zeroBalance": round(r.zero_balance, 3), "products": round(r.products, 2),
        "active": round(r.active, 3), "card": round(r.credit_card, 3),
        "lostRevenue": int(r.realised_loss_eur), "atRiskRevenue": int(round(r.forward_risk_eur)),
        "shareOfChurn": round(r.share_of_churn, 4)})
assert sum(s["lostRevenue"] for s in segments) == int(bank.churn.sum()) * REVENUE_PER_CUSTOMER

orr = pd.read_csv(P / "drivers_odds_ratios.csv")
odds = [{"feature": r.feature, "or": round(r.odds_ratio, 3), "lo": round(r.ci_lo, 3), "hi": round(r.ci_hi, 3),
         "significant": bool(r.significant)} for r in orr.sort_values("odds_ratio", ascending=False).itertuples()]
model = json.loads((P / "drivers_model_stats.json").read_text())

q1 = pd.read_csv(P / "sql_q1.csv").head(10)
q2 = pd.read_csv(P / "sql_q2.csv")
q3 = pd.read_csv(P / "sql_q3.csv")
q4 = pd.read_csv(P / "sql_q4.csv")
q4cal = pd.read_csv(P / "sql_q4_calibration.csv")
q4val = json.loads((P / "sql_q4_validation.json").read_text())

audit = pd.concat([pd.read_csv(P / "audit_bank.csv"), pd.read_csv(P / "audit_b_c.csv")])
audit = audit[audit.why.notna() & (audit.why != "")]

stats = json.loads((P / "profile_stats.json").read_text())

# ---------------------------------------------------------------- transactions (Dataset B)
cats = pd.read_csv(P / "b_categories.csv").sort_values("rank_spend")
coh = pd.read_csv(P / "b_cohorts.csv")
txn = pd.read_parquet(P / "b_txn.parquet", columns=["is_fraud"])
cardholders = pd.read_csv(P / "b_cardholders.csv")
fraud = {"transactions": int(len(txn)), "fraudTransactions": int(txn.is_fraud.sum()),
         "fraudRate": round(float(txn.is_fraud.mean()), 5),
         "genuineCardholders": int(len(cardholders)),
         "cardholdersWithFraud": round(float(cardholders.any_fraud.mean()), 4)}

# ---------------------------------------------------------------- join validation
jauc = pd.read_csv(P / "join_auc.csv")
jft = pd.read_csv(P / "join_feature_tests.csv")
rep = pd.read_csv(P / "join_representativeness.csv")
enriched = pd.read_csv(P / "bank_enriched_draw0.csv", usecols=["match_level"])
coverage = round(float(enriched.match_level.str.startswith("full").mean()), 4)

# ---------------------------------------------------------------- telco (Dataset C)
tel = pd.read_csv(P / "telco_features.csv").rename(columns={"Churn": "churn"})
tel["tenure_years"] = tel.tenure_years.clip(upper=5)
telco = {
    "customers": int(len(tel)), "churnRate": round(tel.churn.mean(), 4),
    "byTenure": rate_rows(tel, "tenure_years"),
    "byServices": rate_rows(tel, "n_services"),
    "byContract": rate_rows(tel, "Contract", order=["Month-to-month", "One year", "Two year"]),
    "byPayment": sorted(rate_rows(tel, "PaymentMethod"), key=lambda r: -r["rate"]),
}

# ---------------------------------------------------------------- BankChurners: real behaviour + churn on the same customer
bc = pd.read_csv("data/raw/BankChurners.csv")
bc["churn"] = (bc.Attrition_Flag == "Attrited Customer").astype(int)
bc["ct_change_q"] = pd.qcut(bc.Total_Ct_Chng_Q4_Q1, 5, labels=["Fell most", "2", "3", "4", "Held up best"]).astype(str)
bc_med = bc.groupby("churn")[["Total_Trans_Ct", "Total_Ct_Chng_Q4_Q1"]].median()
bankchurners = {
    "customers": int(len(bc)), "churnRate": round(bc.churn.mean(), 4),
    "byRelationships": rate_rows(bc, "Total_Relationship_Count"),
    "byInactiveMonths": rate_rows(bc[bc.Months_Inactive_12_mon.between(1, 6)], "Months_Inactive_12_mon"),
    "byActivityChange": rate_rows(bc, "ct_change_q", order=["Fell most", "2", "3", "4", "Held up best"]),
    "medianTxnChurned": int(bc_med.loc[1, "Total_Trans_Ct"]), "medianTxnRetained": int(bc_med.loc[0, "Total_Trans_Ct"]),
    "medianChangeChurned": round(bc_med.loc[1, "Total_Ct_Chng_Q4_Q1"], 3),
    "medianChangeRetained": round(bc_med.loc[0, "Total_Ct_Chng_Q4_Q1"], 3),
    "emThreshold": round(float(bc.Total_Ct_Chng_Q4_Q1.quantile(0.2)), 3),
}

# ---------------------------------------------------------------- experiment inputs
s3 = bank[bank.seg == "S3"]
new_single_per_year = int(((bank.Tenure == 0) & (bank.products == 1)).sum())


def n_per_arm(p1, d, alpha=0.05, power=0.80):
    p2 = p1 - d
    pb = (p1 + p2) / 2
    za, zb = norm.ppf(1 - alpha / 2), norm.ppf(power)
    return math.ceil((za * math.sqrt(2 * pb * (1 - pb)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / d ** 2)


assert n_per_arm(0.204, 0.02) == 6136
experiment = {"baseline": 0.204, "mde": 0.02, "alpha": 0.05, "power": 0.80, "nPerArm": n_per_arm(0.204, 0.02),
              "eligible": int((s3.churn == 0).sum()), "segmentChurn": round(s3.churn.mean(), 4),
              "singleProductChurn": round(bank[bank.products == 1].churn.mean(), 4),
              "newSingleProductPerYear": new_single_per_year,
              "eligibleWithCard": round(s3[s3.churn == 0].HasCrCard.mean(), 3),
              "eligibleZeroBalance": round((s3[s3.churn == 0].Balance == 0).mean(), 3)}

site = {
    "meta": {"revenuePerCustomer": REVENUE_PER_CUSTOMER, "generatedBy": "src/12_export_site_data.py"},
    "kpis": {"customers": int(len(bank)), "churned": int(bank.churn.sum()), "churnRate": round(bank.churn.mean(), 4),
             "lostRevenue": int(bank.churn.sum()) * REVENUE_PER_CUSTOMER,
             "atRiskRevenue": int(sum(s["atRiskRevenue"] for s in segments)),
             "activeShare": round(bank.IsActiveMember.mean(), 4)},
    "dims": {k: [str(v) for v in vals] for k, vals in DIMS.items()},
    "cube": cube,
    "segments": segments,
    "odds": odds, "model": model,
    "profile": {"ageMedian": {k: v["median"] for k, v in stats["age_by_geo"].items()},
                "tenureChi2P": round(stats["tenure"]["chi2_independence_p"], 3),
                "tenureSpearman": round(stats["tenure"]["spearman_rho"], 3),
                "zeroBalanceShare": stats["balance"]["zero_share"],
                "zeroBalanceGermany": stats["balance"]["zero_share_by_geo"]["Germany"],
                "zeroByProducts": stats["balance"]["churn_by_products_x_zero_FR_ES"]},
    "sql": {"q1": q1.to_dict("records"), "q2": q2.to_dict("records"), "q3": q3.to_dict("records"),
            "q4Top": q4.head(10).to_dict("records"), "q4Tiers": q4.risk_tier.value_counts().to_dict(),
            "q4Calibration": q4cal.to_dict("records"), "q4Validation": q4val},
    "audit": audit[["dataset", "column", "issue", "found", "action", "why"]].fillna("").to_dict("records"),
    "transactions": {"categories": cats[["category", "spend_share", "txn_share", "rank_spend", "rank_freq", "median_amt"]]
                     .round(4).to_dict("records"),
                     "cohorts": coh.round(3).to_dict("records"), "fraud": fraud},
    "join": {"auc": jauc.round(4).to_dict("records"), "features": jft.round(5).to_dict("records"),
             "representativeness": rep.to_dict("records"), "coverage": coverage},
    "telco": telco,
    "bankchurners": bankchurners,
    "experiment": experiment,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(site, separators=(",", ":"), default=lambda o: o.item() if hasattr(o, "item") else str(o)))
print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB): {len(cube)} cube cells, {len(segments)} segments")
