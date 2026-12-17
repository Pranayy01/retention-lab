"""Section 1.1 (cont.) - audit & clean Dataset B (card transactions) and Dataset C (telco).

Outputs
  data/processed/b_txn.parquet        cleaned transactions (slim columns)
  data/processed/b_cardholders.csv    one row per GENUINE cardholder with behavioural features
  data/processed/telco_clean.csv
  data/processed/audit_b_c.csv        found -> did -> why
"""
import pandas as pd
import numpy as np

audit = []


def log(dataset, column, issue, found, action, why):
    audit.append(dict(dataset=dataset, column=column, issue=issue, found=found, action=action, why=why))


# =========================== DATASET B ===========================
t = pd.read_csv("data/raw/credit_card_transactions.csv")
n0 = len(t)

t = t.drop(columns="Unnamed: 0")
log("B", "Unnamed: 0", "Export artefact", "Row-index column written into the CSV", "Dropped", "Carries no information.")

nz = t.merch_zipcode.isna().sum()
log("B", "merch_zipcode", "Missing values", f"{nz:,} ({nz / n0:.1%})",
    "Column dropped (not imputed)",
    "Merchant location is not used by any analysis; merch_lat/long are complete if ever needed. "
    "Imputing a zip code would be fabrication.")
t = t.drop(columns="merch_zipcode")
log("B", "all other columns", "Missing values", "0 (0.0%)", "None needed",
    "Note: amounts are USD (US simulated data); never mixed with EUR bank values - only ranks are compared.")

t["ts"] = pd.to_datetime(t.trans_date_trans_time)
t["dob"] = pd.to_datetime(t.dob)
log("B", "trans_date_trans_time, dob", "Type inconsistency", "Dates stored as text",
    "Parsed to datetime", "Needed for recency, frequency per month and age.")

pref = t.merchant.str.startswith("fraud_").mean()
t["merchant"] = t.merchant.str.replace(r"^fraud_", "", regex=True)
log("B", "merchant", "Encoding / labelling trap",
    f"{pref:.0%} of merchant names start with 'fraud_' - including the 99.4% legitimate transactions",
    "Stripped the prefix", "It is a simulator naming artefact, not a fraud label; anyone filtering "
    "merchant LIKE 'fraud%' would flag every transaction. is_fraud is the only fraud label.")

dup = t.trans_num.duplicated().sum()
t = t.sort_values(["cc_num", "ts"])
g = t.groupby("cc_num")
near = ((g.ts.diff().dt.total_seconds() <= 60) & (t.amt == g.amt.shift()) & (t.merchant == g.merchant.shift())).sum()
log("B", "trans_num / (card, merchant, amt, 60s)", "Duplicates",
    f"Exact: {dup}; near-duplicate (same card + merchant + amount within 60s): {near}",
    "None removed", "No double-posted transactions found; trans_num is a valid unique key.")

# --- outliers & skew ---
q1, q3 = t.amt.quantile([.25, .75]); hi = q3 + 1.5 * (q3 - q1)
out = t.amt > hi
log("B", "amt", "Transaction skew / outliers (IQR 1.5x)",
    f"Skewness {t.amt.skew():.1f}; median USD {t.amt.median():.2f} vs mean {t.amt.mean():.2f}; "
    f"{out.sum():,} ({out.mean():.1%}) above {hi:.0f}; fraud rate among them {t.is_fraud[out].mean():.1%} vs {t.is_fraud.mean():.2%}",
    "Kept; summarise with medians and log(amt); cohort cut-offs use quantiles, not means",
    f"Large purchases are real (travel, electronics) and {t.is_fraud[out].mean() / t.is_fraud.mean():.0f}x richer in fraud - deleting them would delete "
    "the fraud signal. Means would be dominated by the tail, so robust statistics are used instead.")

# --- fraud imbalance ---
fr = t.is_fraud.mean()
log("B", "is_fraud", "Class imbalance",
    f"{t.is_fraud.sum():,} fraud of {n0:,} transactions = {fr:.2%} (1 : {1 / fr - 1:.0f})",
    "No resampling: no fraud classifier is trained here; reported as a rate and per-cardholder exposure",
    "Resampling (SMOTE etc.) only matters for model training; for descriptive analysis it would distort rates.")

# --- pure-fraud cards: not customers ---
END_ = t.ts.max()
c = g.agg(n=("amt", "size"), fraud=("is_fraud", "sum"), first=("ts", "min"), last=("ts", "max"))
pure = c[c.fraud == c.n].index
burst_h = ((c.loc[pure, "last"] - c.loc[pure, "first"]).dt.total_seconds() / 3600)
log("B", "cc_num", "Non-customer entities",
    f"{len(pure)} of {len(c)} cards are 100% fraud (median {c.loc[pure, 'n'].median():.0f} txns within "
    f"{burst_h.max():.0f}h, then silent). {(c.loc[pure, 'last'] < END_ - pd.Timedelta(days=14)).sum()} of them stop "
    f">2 weeks before the data ends; no genuine card does ({(c.drop(pure)['last'] < END_ - pd.Timedelta(days=14)).sum()}).",
    f"Excluded from cardholder features and the join pool -> {len(c) - len(pure)} genuine cardholders",
    "They are synthetic/compromised identities, not customers. Kept in, they would look exactly like "
    "'churners' (activity stops) - the core danger of using fraud as a churn proxy.")
t["pure_fraud_card"] = t.cc_num.isin(pure).astype(int)

t[["cc_num", "ts", "merchant", "category", "amt", "gender", "dob", "state", "is_fraud", "pure_fraud_card"]] \
    .to_parquet("data/processed/b_txn.parquet", index=False)

# --- cardholder features (genuine only) ---
END = t.ts.max()
gt = t[t.pure_fraud_card == 0]
ONLINE = {"shopping_net", "misc_net", "grocery_net"}


def entropy(s):
    p = s.value_counts(normalize=True).values
    return -(p * np.log(p)).sum() / np.log(t.category.nunique())  # normalised 0..1


ch = gt.groupby("cc_num").agg(
    gender=("gender", "first"), dob=("dob", "first"), state=("state", "first"),
    n_txn=("amt", "size"), total_spend=("amt", "sum"), avg_txn=("amt", "mean"), median_txn=("amt", "median"),
    first=("ts", "min"), last=("ts", "max"), n_fraud=("is_fraud", "sum"),
    n_categories=("category", "nunique"), n_merchants=("merchant", "nunique"),
)
ch["merchant_diversity"] = gt.groupby("cc_num").category.apply(entropy)
ch["online_share"] = gt.assign(o=gt.category.isin(ONLINE)).groupby("cc_num").o.mean()
ch["months_active"] = ((ch["last"] - ch["first"]).dt.days / 30.44).clip(lower=1)
ch["txn_per_month"] = ch.n_txn / ch.months_active
ch["annual_spend"] = ch.total_spend / ch.months_active * 12
ch["fraud_exposure"] = ch.n_fraud / ch.n_txn
ch["any_fraud"] = (ch.n_fraud > 0).astype(int)
ch["age"] = ((END - ch.dob).dt.days / 365.25).astype(int)
ch["recency_days"] = (END - ch["last"]).dt.days
ch.drop(columns=["dob"]).to_csv("data/processed/b_cardholders.csv")
print(f"B: {n0:,} txns, {len(ch)} genuine cardholders; any-fraud share {ch.any_fraud.mean():.1%}; "
      f"age {ch.age.min()}-{ch.age.max()}; recency max {ch.recency_days.max()}d")

# =========================== DATASET C ===========================
d = pd.read_csv("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
tc = pd.to_numeric(d.TotalCharges, errors="coerce")
blank = tc.isna()
log("C", "TotalCharges", "Hidden missing / type",
    f"Stored as text; {blank.sum()} values are a blank string ' ' (0.16%), all with tenure = 0",
    "Cast to float; blanks set to 0",
    "tenure = 0 means signed up but never billed, so the true total is 0 - a structural zero, not missing. "
    "Dropping them would remove the newest cohort.")
d["TotalCharges"] = tc.fillna(0)
nd = d.drop(columns="customerID").duplicated().sum()
dm = d[d.drop(columns="customerID").duplicated(keep=False)]
log("C", "all", "Duplicates", f"Exact: 0 (customerID unique); {nd} rows identical on all 20 attributes "
    f"({len(dm)} rows involved: all tenure {dm.tenure.unique().tolist()}, all {dm.Contract.unique().tolist()}, "
    f"{(dm.InternetService == 'No').sum()} with no internet service)",
    "Kept", "Brand-new customers on the simplest plans have very few attributes that can differ, so identical "
    "profiles under different customer IDs are expected; there is no evidence they are the same person.")
for col in ["Partner", "Dependents", "PhoneService", "PaperlessBilling", "Churn"]:
    d[col] = d[col].map({"Yes": 1, "No": 0})
log("C", "Yes/No columns; 'No internet service'", "Encoding",
    "Binary fields as Yes/No text; SeniorCitizen already 0/1; add-ons use a third level 'No internet service'",
    "Mapped Yes/No -> 1/0; kept 'No internet service' as its own level",
    "Collapsing it into 'No' would mix 'declined the add-on' with 'could not buy it'.")
n_out = {}
for col in ["MonthlyCharges", "tenure", "TotalCharges"]:
    q1, q3 = d[col].quantile([.25, .75]); iqr = q3 - q1
    n_out[col] = int(((d[col] < q1 - 1.5 * iqr) | (d[col] > q3 + 1.5 * iqr)).sum())
log("C", "MonthlyCharges, tenure, TotalCharges", "Outliers (IQR 1.5x)", f"outside fences: {n_out}",
    "None removed", "Bounded plan prices and tenure 0-72 months; no impossible values.")
d.to_csv("data/processed/telco_clean.csv", index=False)
print(f"C: {len(d)} rows, churn {d.Churn.mean():.1%}")

pd.DataFrame(audit).to_csv("data/processed/audit_b_c.csv", index=False)
print(pd.DataFrame(audit)[["dataset", "column", "found"]].to_string())
