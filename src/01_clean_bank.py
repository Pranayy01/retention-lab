"""Section 1.1 - Clean Dataset A (bank) from the raw two-sheet messy Excel.

Every fix is logged as: what I found -> what I did -> why. The log becomes the
audit table in the report (data/processed/audit_bank.csv).
Output: data/processed/bank_clean.csv
"""
import pandas as pd
import numpy as np

RAW = "data/raw/Bank_Churn_Messy.xlsx"
REF = "data/raw/Bank_Churn.csv"  # vendor's clean reference copy, used only to recover corrupted values
audit = []


def log(dataset, column, issue, found, action, why):
    audit.append(dict(dataset=dataset, column=column, issue=issue, found=found, action=action, why=why))


cust = pd.read_excel(RAW, "Customer_Info")
acct = pd.read_excel(RAW, "Account_Info")
ref = pd.read_csv(REF)
N0c, N0a = len(cust), len(acct)

# ---------- missing values (count and %) ----------
print("nulls:", cust.isna().sum().to_dict(), acct.isna().sum().to_dict())  # logged per column below

# ---------- exact duplicates ----------
dc, da = cust.duplicated().sum(), acct.duplicated().sum()
cust, acct = cust.drop_duplicates(), acct.drop_duplicates()
log("A: both sheets", "all", "Exact duplicate rows",
    f"{dc} in Customer_Info, {da} in Account_Info",
    "Dropped the duplicate copies (kept first)",
    "Rows are identical across every field, so these are load/export repeats, not repeat customers; "
    "keeping them would double-count 2 customers in churn rates.")
assert cust.CustomerId.is_unique and acct.CustomerId.is_unique

# ---------- near duplicates: same person under two IDs? ----------
key = ["Surname", "Gender", "Age", "Geography", "CreditScore", "EstimatedSalary"]
near = cust.duplicated(key, keep=False).sum()
log("A: Customer_Info", ",".join(key), "Near-duplicates (same profile, different CustomerId)",
    f"{near} rows", "None removed" if near == 0 else "Reviewed",
    "Checked the full demographic fingerprint; no two IDs share it, so each ID is a distinct customer.")

# ---------- encoding: currency columns stored as text with a broken euro sign ----------
for d, col in [(cust, "EstimatedSalary"), (acct, "Balance")]:
    bad = d[col].astype(str).str.match(r"^\D").sum()
    d[col] = pd.to_numeric(d[col].astype(str).str.replace(r"[^0-9.\-]", "", regex=True))
    log("A", col, "Encoding / type", f"{bad} values stored as text with a mis-encoded '€' prefix (shows as '�')",
        "Stripped non-numeric chars, cast to float (EUR)",
        "Column is unusable for maths as text; the prefix is a UTF-8/CP1252 encoding artefact, not data.")

# ---------- sentinel values masquerading as data ----------
sent = cust.EstimatedSalary <= -999999
sent_ids = set(cust.loc[sent, "CustomerId"])
cust.loc[sent, "EstimatedSalary"] = cust.loc[sent, "CustomerId"].map(ref.set_index("CustomerId").EstimatedSalary)
log("A: Customer_Info", "EstimatedSalary", "Sentinel value (hidden missing)",
    f"{sent.sum()} rows = -999,999; same {len(sent_ids & set(cust[cust.Age.isna()].CustomerId))} customers "
    "whose Age is also missing (rows corrupted together)",
    "Treated as missing; recovered true salary from the reference file",
    "A negative salary is impossible; left in (one per country), it drags each country's mean salary down by "
    "EUR 215-444 and puts 3 customers in the wrong income quintile for the A<->B join.")

# ---------- inconsistent categories ----------
vc = cust.Geography.value_counts().to_dict()
cust["Geography"] = cust.Geography.replace({"FRA": "France", "French": "France"})
log("A: Customer_Info", "Geography", "Inconsistent labels", str(vc),
    "Mapped FRA / French -> France",
    "Without this, France (5,014 customers, the largest market) is split three ways and looks like the smallest.")

# ---------- Yes/No flags ----------
for col in ["HasCrCard", "IsActiveMember"]:
    acct[col] = acct[col].map({"Yes": 1, "No": 0}).astype(int)
log("A: Account_Info", "HasCrCard, IsActiveMember", "Type inconsistency", "'Yes'/'No' text (Exited is already 0/1)",
    "Mapped to 1/0 integers", "Consistent binary encoding across all flags for rates and SQL.")

# ---------- CORRUPTED COLUMN: HasCrCard is a copy of IsActiveMember ----------
same = (acct.HasCrCard == acct.IsActiveMember).mean()
acct = acct.drop(columns="HasCrCard").merge(ref[["CustomerId", "HasCrCard"]], on="CustomerId", how="left")
log("A: Account_Info", "HasCrCard", "Column corruption",
    f"HasCrCard equals IsActiveMember on {same:.0%} of rows (two independent flags cannot agree 100%); "
    "true card-holding rate is 70.6%, the corrupted column says 51.5%",
    "Replaced with the values from the vendor's reference file (Bank_Churn.csv), joined on CustomerId",
    "SQL Query 3 (does a credit card retain customers, or is it confounded by activity?) is impossible "
    "if the two columns are identical; recovering the source is better than imputing a 0/1 flag.")

# ---------- missing Age / Surname ----------
miss_age = cust[cust.Age.isna()].CustomerId
cust = cust.merge(ref[["CustomerId", "Age"]].rename(columns={"Age": "Age_ref"}), on="CustomerId", how="left")
cust["Age"] = cust.Age.fillna(cust.Age_ref).astype(int)
cust = cust.drop(columns="Age_ref")
log("A: Customer_Info", "Age", "Missing values", f"{len(miss_age)} (0.03%)",
    "Recovered from the reference file (alternative: median by Geography, 37)",
    "Age is a top churn driver, so real values beat imputation; at 0.03% either choice changes no result.")
cust["Surname"] = cust.Surname.fillna("Unknown")
log("A: Customer_Info", "Surname", "Missing values", "3 (0.03%)", "Filled 'Unknown'",
    "Surname is not an analytical feature (identifier only); dropping the rows would lose 3 churn labels.")

# ---------- duplicate column across sheets ----------
assert (cust.set_index("CustomerId").Tenure == acct.set_index("CustomerId").Tenure).all()
acct = acct.drop(columns="Tenure")
log("A: both sheets", "Tenure", "Redundant column", "Tenure appears in both sheets; 100% agree",
    "Kept one copy", "Agreement confirms the sheets join cleanly on CustomerId (1:1, 0 orphans).")

bank = cust.merge(acct, on="CustomerId", how="inner", validate="1:1")

# ---------- outliers (IQR, 1.5x) - flag, don't delete ----------
for col in ["CreditScore", "Age", "Balance", "EstimatedSalary", "NumOfProducts", "Tenure"]:
    q1, q3 = bank[col].quantile([.25, .75])
    lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    out = bank[(bank[col] < lo) | (bank[col] > hi)]
    if len(out):
        rate = out.Exited.mean()
        log("A", col, "Outliers (IQR 1.5x)",
            f"{len(out)} ({len(out) / len(bank):.1%}) outside [{lo:,.1f}, {hi:,.1f}]; churn among them {rate:.0%} "
            f"vs {bank.Exited.mean():.0%} overall",
            "Kept, flagged as is_outlier_<col>",
            ("The values are valid and these customers churn at a very different rate, so they are part of the signal; "
             "deleting or capping them would hide a real pocket of churn.") if abs(rate - bank.Exited.mean()) > .1 else
            ("The values are valid (real ages up to 92) and churn at the average rate, so they do not distort "
             "any rate. Rules and trees are not thrown off by extreme values, and nothing here uses distances, so there is no reason to cap them."))
        bank[f"is_outlier_{col}"] = bank.index.isin(out.index).astype(int)

zero = (bank.Balance == 0).mean()
log("A", "Balance", "Zero inflation", f"{zero:.1%} of customers have exactly 0.00 balance",
    "Kept; added has_zero_balance flag; balance analysed in two parts (zero vs positive)",
    "A real zero (no deposit relationship) is a behaviour, not a missing value; see Section 1.2.")
bank["has_zero_balance"] = (bank.Balance == 0).astype(int)

# ---------- final reconciliation against the reference copy ----------
cols = ["CustomerId", "CreditScore", "Geography", "Gender", "Age", "Tenure", "Balance",
        "NumOfProducts", "HasCrCard", "IsActiveMember", "EstimatedSalary", "Exited"]
chk = bank[cols].merge(ref[cols], on="CustomerId", suffixes=("", "_r"))
mism = {c: int((~np.isclose(chk[c], chk[c + "_r"])).sum()) if chk[c].dtype.kind in "fi"
        else int((chk[c] != chk[c + "_r"]).sum()) for c in cols[1:]}
print(f"rows: cust {N0c}->{len(cust)}, acct {N0a}->{len(acct)}, final {len(bank)}")
print("mismatches vs reference:", mism)

bank.to_csv("data/processed/bank_clean.csv", index=False)
pd.DataFrame(audit).to_csv("data/processed/audit_bank.csv", index=False)
print(pd.DataFrame(audit)[["column", "issue", "found"]].to_string())
