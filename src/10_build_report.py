"""Build report/retention_lab_report.html (then printed to PDF with headless Edge).
Tables are read from data/processed so the report can never drift from the analysis."""
import base64
import math
import re
import pandas as pd

P = "data/processed/"


SINGLE_PANEL = {"03_tenure_paradox.png": 82, "04_products_churn.png": 78, "05_category_volume_vs_frequency.png": 90,
                "06_cardholder_cohorts.png": 85}   # one-panel charts do not need the full page width


def img(name, alt):
    b64 = base64.b64encode(open(f"charts/{name}", "rb").read()).decode()
    width = SINGLE_PANEL.get(name, 100)
    return f'<figure><img src="data:image/png;base64,{b64}" alt="{alt}" style="max-width:{width}%"></figure>'


def table(df, escape=True, cls="t", **kw):
    return df.to_html(index=False, border=0, classes=cls, escape=escape, **kw)


# ---------------- tables from the pipeline ----------------
aud = pd.concat([pd.read_csv(P + "audit_bank.csv"), pd.read_csv(P + "audit_b_c.csv")])
aud = aud[aud.why.notna() & (aud.why != "")]
aud.columns = ["Dataset", "Column", "Issue", "What I found", "What I did", "Why this was right"]

missing = pd.DataFrame([
    ["A", "Surname", "3", "0.03%", "Filled 'Unknown' (identifier only)"],
    ["A", "Age", "3", "0.03%", "Recovered from reference copy"],
    ["A", "EstimatedSalary (hidden: -999,999)", "3", "0.03%", "Recovered from reference copy"],
    ["A", "all other 10 columns", "0", "0%", "-"],
    ["B", "merch_zipcode", "195,973", "15.1%", "Dropped column (unused)"],
    ["B", "all other 22 columns", "0", "0%", "-"],
    ["C", "TotalCharges (hidden: ' ')", "11", "0.16%", "Set to 0 (tenure = 0, never billed)"],
    ["C", "all other 20 columns", "0", "0%", "-"],
], columns=["Dataset", "Column", "Missing (count)", "% of rows", "Treatment"])

coh = pd.read_csv(P + "b_cohorts.csv")
coh = pd.DataFrame({"Cohort": coh.cohort, "Cardholders": coh.cardholders, "Txns / month": coh.txn_per_month.round(0).astype(int),
                    "Median ticket (USD)": coh.median_txn.round(0).astype(int),
                    "Annual spend (USD k)": (coh.annual_spend / 1000).round(0).astype(int), "Median age": coh.age.round(0).astype(int),
                    "Online share": (coh.online_share * 100).round(0).astype(int).astype(str) + "%",
                    "Had >=1 fraud": (coh.any_fraud * 100).round(0).astype(int).astype(str) + "%"})

rep = pd.read_csv(P + "join_representativeness.csv")
rep_num = rep[rep.variable.isin(["Age", "Balance", "CreditScore", "NumOfProducts", "IsActiveMember", "Exited"])]
rep_t = pd.DataFrame({"Variable": rep_num.variable, "Enriched (99.6%)": pd.to_numeric(rep_num.enriched_mean).round(3),
                      "All customers": pd.to_numeric(rep_num.all_mean).round(3),
                      "Std. mean diff": pd.to_numeric(rep_num.std_mean_diff).round(3)})

ft = pd.read_csv(P + "join_feature_tests.csv")
names = {"avg_txn": "Avg. transaction value (USD)", "txn_per_month": "Transactions / month", "merchant_diversity": "Merchant diversity (0-1)",
         "fraud_exposure": "Fraud exposure (share of txns)", "online_share": "Online share"}
ft_t = pd.DataFrame({"Feature": ft.feature.map(names),
                     "Churner - non-churner (as joined)": ft.apply(lambda r: f"{r.raw_diff:+.4f} [{r.raw_lo:+.4f}, {r.raw_hi:+.4f}]", axis=1),
                     "Relative gap": (ft.rel_diff * 100).round(1).astype(str) + "%",
                     "Draws with p<0.05": (ft.share_sig * 100).round(0).astype(int).astype(str) + "%",
                     "Gap within matching cell": ft.apply(lambda r: f"{r.within_diff:+.4f} [{r.within_lo:+.4f}, {r.within_hi:+.4f}]", axis=1)})

seg = pd.read_csv(P + "segments_profile.csv")
seg_t = pd.DataFrame({
    "Segment": seg.segment.str.split(" ", n=1).str[1],
    "Customers (share)": [f"{c:,} ({s:.0%})" for c, s in zip(seg.customers, seg.share_of_base)],
    "Avg age": seg.age.round(0).astype(int), "Female": (seg.female * 100).round(0).astype(int).astype(str) + "%",
    "Germany": (seg.germany * 100).round(0).astype(int).astype(str) + "%",
    "Avg balance (EUR k)": (seg.balance / 1000).round(0).astype(int), "Zero balance": (seg.zero_balance * 100).round(0).astype(int).astype(str) + "%",
    "Active": (seg.active * 100).round(0).astype(int).astype(str) + "%",
    "Joined: txns/mo | avg txn | online": [f"{a:.0f} | ${b:.0f} | {c:.0%}" for a, b, c in zip(seg.j_txn_pm, seg.j_avg_txn, seg.j_online)],
    "Churn rate": (seg.churn_rate * 100).round(1).astype(str) + "%", "Risk": seg.risk_level,
    "EUR lost / yr": [f"{v:,.0f}" for v in seg.realised_loss_eur],
    "Next-yr exposure (EUR)": [f"{v:,.0f}" for v in seg.forward_risk_eur]})

q1 = pd.read_csv(P + "sql_q1.csv").head(6)
q2 = pd.read_csv(P + "sql_q2.csv")
q3 = pd.read_csv(P + "sql_q3.csv")
q4 = pd.read_csv(P + "sql_q4.csv")
q4_tiers = q4.risk_tier.value_counts().reindex(["Critical", "High", "Medium"]).fillna(0).astype(int)
import json
from scipy.stats import norm
q4_val = json.load(open(P + "sql_q4_validation.json"))
q4_cal = pd.read_csv(P + "sql_q4_calibration.csv")
q4_cal_t = pd.DataFrame({"Tier": q4_cal.tier, "Score band": q4_cal.score_band, "Customers (all 10,000)": q4_cal.customers.map("{:,}".format),
                         "Historical churn": (q4_cal.churn_rate * 100).round(1).astype(str) + "%"})
dm = json.load(open(P + "drivers_model_stats.json"))
auc = pd.read_csv(P + "join_auc.csv")
orr = pd.read_csv(P + "drivers_odds_ratios.csv").set_index("feature")
ORd = lambda f: f"{orr.loc[f, 'odds_ratio']:.2f}&times; (95% CI {orr.loc[f, 'ci_lo']:.2f}-{orr.loc[f, 'ci_hi']:.2f})"
or_t = orr.reset_index().sort_values("odds_ratio", ascending=False)
or_t = pd.DataFrame({"Feature (vs reference)": or_t.feature, "Odds ratio": or_t.odds_ratio.round(3),
                     "95% bootstrap CI": [f"{l:.3f} - {h:.3f}" for l, h in zip(or_t.ci_lo, or_t.ci_hi)],
                     "Significant": or_t.significant.map({True: "yes", False: "no"})})
seg_full = pd.read_csv(P + "segments_profile.csv")
s3 = seg_full[seg_full.segment.str.startswith("S3")].iloc[0]
s3_retained = int(round(s3.customers * (1 - s3.churn_rate)))   # only current customers can be offered anything


def n_per_arm(p1, d=0.02):
    p2, za, zb = p1 - d, norm.ppf(0.975), norm.ppf(0.80)
    pb = (p1 + p2) / 2
    return math.ceil((za * (2 * pb * (1 - pb)) ** 0.5 + zb * (p1 * (1 - p1) + p2 * (1 - p2)) ** 0.5) ** 2 / d ** 2)


def mde(k, p1=0.204):   # smallest drop detectable with k customers per arm
    d = 0.005
    while n_per_arm(p1, d) > k:
        d += 0.0005
    return d


assert n_per_arm(0.204) == 6136
_b = pd.read_csv(P + "bank_clean.csv")
new_single = int(((_b.Tenure == 0) & (_b.NumOfProducts == 1)).sum())
n_seg, n_one = n_per_arm(s3.churn_rate), n_per_arm(0.277)
mde_avail = mde(s3_retained // 2)
saved_customers = s3_retained * 0.02
saved_eur = saved_customers * 350
breakeven = saved_eur / s3_retained

audit_summary = pd.DataFrame([
    ["Missing values", "3 Surname, 3 Age (0.03%), plus 3 <b>hidden</b> salary = -999,999 on the same rows -> recovered from reference copy / 'Unknown'",
     "merch_zipcode 15.1% -> column dropped (unused, no imputation)", "11 TotalCharges = ' ' (0.16%), all tenure 0 -> set to 0 (never billed)"],
    ["Types / encoding", "Balance &amp; salary stored as text with broken &euro; -> numeric; Yes/No -> 1/0; FRA / French / France -> France; "
     "<b>HasCrCard = copy of IsActiveMember</b> (100%) -> restored", "'fraud_' prefix on 100% of merchant names -> stripped; dates -> datetime",
     "TotalCharges text -> float; Yes/No -> 1/0; 'No internet service' kept as its own level"],
    ["Outliers (IQR 1.5&times;)", "Credit score &lt; 383 (15) and 4 products (60) churn at <b>100%</b>; age &gt; 62 (359) at the average -> kept and flagged",
     "amt: 5.2% above $193, skewness 42 -> kept; medians and quantile cut-offs used", "0 outside fences"],
    ["Duplicates", "1 + 2 exact (dropped); 0 near-duplicates on the demographic fingerprint", "0 exact; 0 near (same card + merchant + amount within 60s)",
     "0 exact; 22 identical-attribute rows kept (common plans)"],
    ["Dataset B specifics", "-", "Fraud 0.58% (1:172), no resampling; <b>75 fraud-only cards</b> excluded -> 908 genuine cardholders", "-"],
], columns=["Check", "A: bank (10,000)", "B: transactions (1.3M)", "C: telco (7,043)"])

EXEC = ("How many products a customer holds is the clearest signal of whether they stay. Customers with exactly two "
        "products churn at 7.6%, customers with one product churn at 27.7%, and the 3.3% of customers holding three or "
        "more leave at 86%. The pattern holds in every country and every age group, so it is not simply a reflection of "
        "who these customers are. The bank is therefore losing customers in two opposite ways. It under-serves its "
        "single-product base, which is 45% of customers and accounts for an estimated EUR 335,000 of the EUR 713,000 "
        "annual revenue lost to churn (at EUR 350 per customer), and it appears to over-sell a small group into products that do not fit them. A second pattern makes "
        "this worse: inactive customers aged 46 and over churn at 70%, and today the bank only learns about churn after "
        "the customer has gone. My first recommendation is a controlled twelve-month test that offers one well-matched "
        "second product, such as a savings pot, to single-product customers, with a firm rule never to push anyone beyond "
        "two products, and to roll it out market by market only if the test confirms the effect.")
wc = len(re.findall(r"\b[\w.,%'-]+\b", EXEC.replace("EUR ", "EUR_")))
assert 150 <= wc <= 200, wc

metrics_html = table(pd.DataFrame([
    ["Engagement Momentum (EM)", "EM = transactions in the last 30 days / (transactions in days 31-120 / 3), per customer, so recent use is compared with the customer's own usual level and the two windows do not overlap. A customer with fewer than 3 transactions in days 31-120 gets no EM and is reported as 'low activity' instead, which avoids dividing by zero. Alert when EM stays below 0.55 for two weeks running; 0.55 is a starting point taken from BankChurners and should be recalibrated on the bank's own data. Inputs: card and account transactions. Calculated weekly.",
     "It falls before the customer leaves. In BankChurners, the fifth of customers whose activity dropped most churned at 42%, against 7% for the fifth whose activity held up best.", "A daily per-customer count of transactions in the data warehouse, and a weekly scoring job that feeds the alert."],
    ["Product Fit Ratio (PFR)", "Share of customers with exactly 2 active products, plus a count of customers who moved to 3+ products in the last 90 days. Inputs: product holdings with open dates. Monthly.",
     "Product holding can be seen while the customer is still here, unlike Exited: one product means 28% churn and 3+ means 83-100%, even with age, activity and country held equal.", "Open and close dates for each product (today only a count exists), and which channel sold it."],
    ["Primary-Account Share (PAS)", "Share of customers whose salary is paid into the account or who have 2+ active direct debits. Inputs: incoming-payment classification and the direct-debit mandate table. Monthly.",
     "Switching banks starts with moving salary and bills, so a fall shows up before the account closes. In telco, autopay customers churn at about a third of the rate of manual payers (15-17% vs 45%).", "Detection of recurring payers (such as employers) on incoming payments, and direct-debit mandate events in the data platform."],
], columns=["Metric", "Definition (formula, inputs, frequency)", "Why it warns early", "What must be built"]))

ORp = lambda f: (f"{orr.loc[f, 'odds_ratio']:.1f} times the odds of leaving "
                f"(95% range {orr.loc[f, 'ci_lo']:.1f}-{orr.loc[f, 'ci_hi']:.1f})")
S = {r.segment[:2]: r for r in seg_full.itertuples()}
k = lambda seg_id: f"EUR {S[seg_id].realised_loss_eur / 1000:.0f}k"
recs = pd.DataFrame([
    ["1", "<b>Offer single-product customers one well-matched second product</b>, tested first (4.3)",
     f"One product: 27.7% churn, against 7.6% with two. The largest pool of lost revenue, {k('S3')} a year.",
     "12-month churn in the A/B test; second-product take-up within 90 days"],
    ["2", "<b>Stop cross-selling past two products</b> unless the customer asks",
     f"86% of customers with 3+ products left ({k('S1')} a year). In telco, more services mean <i>less</i> churn, so these bundles look sold, not chosen.",
     "Product Fit Ratio: customers moving to 3+ products, and their churn"],
    ["3", "<b>Catch disengagement before the customer leaves</b>, starting with inactive customers aged 46+",
     f"67-70% of them leave ({k('S2')} a year), and today the bank only sees churn once it has happened.",
     "Engagement Momentum alert, followed by relationship-manager contact within 30 days"],
    ["4", "<b>Become the customer's main account</b> (salary in, bills out)",
     "Telco customers on automatic payment churn at 15-17%, manual payers at 45%. The bank does not record whether it is anyone's main bank.",
     "Primary-Account Share"],
], columns=["#", "Product move", "Why", "How we will know it works"])
st = json.load(open(P + "profile_stats.json"))
ks = st["age_ks"]
tests_t = pd.DataFrame([
    ["Age distribution differs by country?", "Kruskal-Wallis", f"p = {st['age_kruskal_p']:.1e}",
     "Yes, statistically, but medians are 37 / 38 / 37"],
    ["How far apart? France vs Germany", "Kolmogorov-Smirnov distance", f"D = {ks['France-Germany']['D']:.2f}, p = {ks['France-Germany']['p']:.1e}",
     "Small: the curves differ by at most 8 points"],
    ["France vs Spain", "Kolmogorov-Smirnov distance", f"D = {ks['France-Spain']['D']:.2f}, p = {ks['France-Spain']['p']:.2f}", "No clear difference"],
    ["Age-band mix by country", "Chi-square", f"p = {st['ageband_geo_chi2_p']:.1e}", "Germany has more 46-60s (20% vs 15-16%)"],
    ["Shape of positive balances", "Skewness", f"{st['balance']['positive_skew']:.2f}", "Roughly symmetric around EUR 120k; the zeros are a separate group"],
    ["Tenure vs churn, trend", "Spearman correlation", f"rho = {st['tenure']['spearman_rho']:.3f}, p = {st['tenure']['spearman_p']:.2f}", "No trend"],
    ["Tenure vs churn, any shape", "Chi-square over 11 tenure years", f"p = {st['tenure']['chi2_independence_p']:.2f}", "No relationship of any shape"],
    ["Tenure with other factors held equal", "Logistic regression", ORd("Tenure (+1 yr)").replace("&times;", "x"),
     "Detectable but negligible: about 2% lower odds per year"],
    ["Spend rank vs frequency rank (14 categories)", "Spearman correlation", "rho = 0.88", "Broad agreement, but different leaders"],
], columns=["Question", "Test", "Result", "What it means"])

# ---------- reader-facing versions of the main tables (full detail stays in the appendices) ----------
recs = pd.DataFrame([
    ["1", "<b>Test a well-matched second product for single-product customers</b>",
     f"They churn at 27.7%, against 7.6% for two-product customers, and are the largest loss: {k('S3')} a year.",
     "12-month churn in the A/B test (4.3); second-product take-up within 90 days"],
    ["2", "<b>Warn early when customers aged 46+ go quiet</b>, and have a relationship manager call",
     f"67-70% of inactive customers aged 46+ leave ({k('S2')} a year). Today the bank only sees churn after it happens.",
     "Engagement Momentum alerts (4.2); 6-month churn of alerted customers"],
    ["3", "<b>Stop selling a third product</b> unless the customer asks, and review those who already have one",
     f"86% of customers with 3+ products left ({k('S1')} a year). In telco, more services mean <i>less</i> churn, so these products look pushed, not wanted.",
     "Product Fit Ratio (4.2): customers moving to 3+ products, and their churn"],
], columns=["#", "What to do", "Why", "How we will know it works"])

seg_main = pd.DataFrame({
    "Segment": seg.segment.str.split(" ", n=1).str[1],
    "Customers": [f"{c:,} ({s_:.0%})" for c, s_ in zip(seg.customers, seg.share_of_base)],
    "Who they are": [f"Age {a:.0f}; {g:.0%} German; balance EUR {b / 1000:.0f}k; {ac:.0%} active"
                     for a, g, b, ac in zip(seg.age, seg.germany, seg.balance, seg.active)],
    "Churn": (seg.churn_rate * 100).round(0).astype(int).astype(str) + "%",
    "Risk": seg.risk_level,
    "Lost per year": [f"EUR {v / 1000:,.0f}k" for v in seg.realised_loss_eur],
    "At risk next year": [f"EUR {v / 1000:,.0f}k" for v in seg.forward_risk_eur]})

coh_main = coh[["Cohort", "Cardholders", "Txns / month", "Median ticket (USD)", "Median age"]]

metrics_html = table(pd.DataFrame([
    ["<b>Engagement Momentum</b><br>(warns of disengagement)",
     "Transactions in the last 30 days &divide; (transactions in days 31-120 &divide; 3). Alert below 0.55 for two weeks running. "
     "Customers with under 3 transactions in days 31-120 are flagged 'low activity' instead. Weekly.",
     "Activity falls before people leave: in BankChurners, the fifth whose activity dropped most churned at 42%, the fifth that held up at 7%. "
     "(0.55 comes from that data; recalibrate on the bank's own.)",
     "A daily per-customer transaction count in the warehouse and a weekly scoring job."],
    ["<b>Product Fit Ratio</b><br>(warns of over-selling)",
     "Share of customers with exactly 2 active products, plus the number who moved to 3+ products in the last 90 days. Monthly.",
     "Products can be seen while the customer is still here: one product means 28% churn, 3+ means 83-100%.",
     "Open and close dates per product (today only a count exists) and the channel that sold it."],
    ["<b>Primary-Account Share</b><br>(warns of switching)",
     "Share of customers whose salary is paid in, or who have 2+ active direct debits. Monthly.",
     "Switching starts with moving salary and bills. In telco, autopay customers churn at a third of the rate of manual payers.",
     "Detection of recurring payers (such as employers) and direct-debit events in the data platform."],
], columns=["Metric", "Definition (formula, frequency)", "Why it warns early", "What must be built"]), escape=False)

pct = lambda v: f"{v * 100:.1f}%"
q1d = pd.DataFrame({"Country": q1.Geography, "Gender": q1.Gender, "Age band": q1.age_band, "Customers": q1.customers,
                    "Left": q1.churned, "Churn rate": q1.churn_rate.map(pct)})
q2d = pd.DataFrame({"Balance": q2.balance_cohort.str[3:], "Customers": q2.total_customers.map("{:,}".format), "Left": q2.churned_customers.map("{:,}".format),
                    "Churn rate": q2.churn_rate.map(pct), "Avg credit score": q2.avg_credit_score.round(0).astype(int),
                    "Avg products": q2.avg_num_products, "vs bank average": q2.churn_rate_vs_bank.map("{:.2f}x".format)})
q3d = pd.DataFrame({"Activity": q3.activity, "Customers, no card": q3.n_no_card.map("{:,}".format),
                    "Customers, card": q3.n_card.map("{:,}".format), "Churn, no card": q3.churn_no_card.map(pct),
                    "Churn, card": q3.churn_card.map(pct), "Card effect": (q3.card_effect_pp * 100).map("{:+.1f} pts".format)})
q4d = pd.DataFrame({"Customer ID": q4.CustomerId, "Score": q4.risk_score, "Tier": q4.risk_tier,
                    "Biggest driver": q4.top_driver_1, "Second": q4.top_driver_2, "Third": q4.top_driver_3}).head(5)

CSS = """
@page { size: A4; margin: 15mm 14mm 16mm; }
.kpis { display: flex; gap: 8px; margin: 14px 0 10px; } .kpi { flex: 1; border: 1px solid #dfe6ee; border-top: 4px solid #257de0;
 border-radius: 6px; padding: 8px 10px; } .kpi.r { border-top-color: #f47230; } .kpi.g { border-top-color: #00a37a; }
.kpi .v { font-size: 19pt; font-weight: 700; color: #1f2933; line-height: 1.1; } .kpi .l { font-size: 8.3pt; color: #5f6b76; }
.toc { columns: 2; font-size: 9.2pt; background: #f7f9fb; border-radius: 6px; padding: 10px 14px; margin: 8px 0 12px; }
.toc div { break-inside: avoid; margin: 1px 0; } .tag { display: inline-block; background: #eef4fc; color: #1f3864; border-radius: 3px;
 padding: 0 5px; font-size: 8pt; margin-left: 4px; }
body { font-family: 'Segoe UI', Calibri, Arial, sans-serif; font-size: 10pt; color: #191919; line-height: 1.45; }
h1 { font-size: 24pt; margin: 0 0 4px; color: #1f2933; letter-spacing: -0.3px; } h2 { font-size: 14.5pt; color: #1f3864; border-bottom: 2px solid #1f3864;
 padding-bottom: 3px; margin-top: 22px; page-break-after: avoid; } h3 { font-size: 12pt; color: #1f2933; margin: 18px 0 6px; page-break-after: avoid; break-after: avoid; page-break-inside: avoid; break-inside: avoid; line-height: 1.25; }
p.lead { page-break-after: avoid; break-after: avoid; }
h3 .no { display: block; font-size: 8pt; font-weight: 700; color: #c0392b; letter-spacing: 0.4px; text-transform: uppercase; margin-bottom: 1px; }
.so { font-size: 9pt; background: #eef8f4; border-left: 3px solid #00a37a; padding: 5px 10px; margin: -2px 0 14px; page-break-inside: avoid; }
p.lead { font-weight: 600; color: #1f2933; margin-bottom: 2px; }
.sub { color: #666; margin-bottom: 14px; } .box { background: #eef3fb; border-left: 4px solid #257de0; padding: 10px 14px; margin: 10px 0; }
.warn { background: #fdf3ec; border-left: 4px solid #f47230; padding: 8px 14px; margin: 10px 0; }
figure { margin: 10px 0; text-align: center; page-break-inside: avoid; } figure img { max-width: 100%; height: auto; }
table.t { border-collapse: collapse; width: 100%; font-size: 8.3pt; margin: 6px 0 10px; page-break-inside: auto; }
table.t tr:nth-child(even) td { background: #f8fafc; } table.t th { background: #1f3864; color: white; text-align: left; padding: 4px 5px; } table.t td { border-bottom: 1px solid #ddd; padding: 3px 5px; vertical-align: top; }
table.t tr { page-break-inside: avoid; } code, pre { font-family: Consolas, monospace; font-size: 8.6pt; }
pre { background: #f6f6f6; padding: 8px; white-space: pre-wrap; font-size: 7.6pt; page-break-inside: avoid; } .pb { page-break-before: always; } ul, ol { margin: 4px 0 8px; padding-left: 20px; }
li { margin: 2px 0; } .small { font-size: 8.5pt; color: #555; } .cap { font-size: 8.8pt; font-weight: 600; color: #1f3864; margin: 10px 0 2px; }
table.audit { table-layout: fixed; } table.audit td { overflow-wrap: anywhere; }
table.audit th:nth-child(1) { width: 9%; } table.audit th:nth-child(2) { width: 13%; } table.audit th:nth-child(3) { width: 10%; }
table.audit th:nth-child(4) { width: 23%; } table.audit th:nth-child(5) { width: 18%; } table.audit th:nth-child(6) { width: 27%; }
"""

html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>The Retention Lab - Why customers leave, and what to do first</title><style>{CSS}</style></head><body>
<h1>Why customers leave, and what to do first</h1>
<div class="sub">The Retention Lab &middot; an independent product analytics case study on public datasets &middot; December 2026<br>
Written for: retail-banking product and analytics teams. The data is a public teaching dataset, probably synthetic; no real bank is described.<br>
Companion files: this report &middot; <code>sql/queries.sql</code> &middot; <code>src/*.py</code> (11 scripts, rerunnable from the raw files) &middot;
<code>notebooks/walkthrough.ipynb</code> &middot; <code>README.md</code> (data dictionary, join and assumptions)</div>
<div class="kpis">
<div class="kpi"><div class="v">20.4%</div><div class="l">churn rate: 2,037 of 10,000 customers</div></div>
<div class="kpi r"><div class="v">EUR 713k</div><div class="l">estimated annual revenue lost to churn (at an assumed EUR 350 per customer per year)</div></div>
<div class="kpi g"><div class="v">7.6%</div><div class="l">churn with exactly 2 products, vs 27.7% with one</div></div>
<div class="kpi r"><div class="v">86%</div><div class="l">churn with 3+ products (3.3% of customers)</div></div>
</div>
<div class="toc">
<div>Executive summary</div><div>What the bank should do first</div>
<div>1.1 Four data problems that changed the answers</div><div>1.2 Products and activity drive churn, not tenure</div>
<div>1.3 How cardholders spend, and why fraud is not churn</div><div>1.4 Look-alike card data adds nothing</div>
<div>2.1 Four customer segments</div><div>2.2 What telecoms shows the bank is missing</div>
<div>3 SQL results</div><div>4.1 Root causes &middot; 4.2 Early-warning measures</div>
<div>4.3 Testing a second-product offer</div><div>What I'd look at next &middot; Limitations &middot; Appendices</div>
</div>

<h2>Executive summary</h2>
<div class="box">{EXEC}</div>

<h2>What the bank should do first</h2>
<p>Three actions, in priority order. Each comes from a finding below and has a measure that shows early whether it is working.</p>
{table(recs, escape=False)}
<p>Longer term, the bank should also aim to become customers' <b>main account</b> (salary in, bills out). In telco data, customers on automatic
payment churn at less than half the rate of those who pay by hand, and the bank does not yet record whether it is anyone's main bank (2.2).</p>
<p>One thing I would <i>not</i> do is make decisions from look-alike card data (1.4). It adds nothing beyond age, gender and income. The bank
needs its customers' real transaction histories.</p>
<p class="small">Each section starts with what I found and then shows the evidence. The statistics and
validation work sit in the appendices for anyone who wants to check them.</p>

<h2>1. Data engineering &amp; exploratory analysis</h2>

<h3><span class="no">1.1 Data quality audit</span>The raw data had four problems that would have changed the answers</h3>
<p>Most issues were routine: numbers stored as text, three spellings of France, a few duplicate rows. Four were not.</p>
<div class="warn"><b>1. A corrupted column.</b> In the raw Excel, the credit-card column is an exact copy of the activity column. Card ownership
would read 51.5% instead of 70.6%, and SQL Query 3 could not be answered. I restored it from the vendor's reference copy.<br>
<b>2. A hidden placeholder.</b> Three salaries are -999,999, on the same three customers whose age is missing.<br>
<b>3. A misleading name.</b> Every merchant in Dataset B starts with "fraud_", including the 99.4% of legitimate transactions.<br>
<b>4. Cards that are not customers.</b> 75 cards in B are entirely fraud: about 10 transactions in two days, then nothing. Left in, they look like customers who left.</div>
<p>Outliers were kept, not deleted: the outlying bank customers (credit score below 383, or 4 products) all churned, so they are part of the
story. After cleaning, Dataset A matches the vendor's clean file on all 110,000 values. Appendix A has missing values per column and the full log.</p>
<p class="cap">Audit summary by check and dataset (found &rarr; did)</p>
{table(audit_summary, escape=False)}

<h3><span class="no">1.2 Customer profile (Dataset A)</span>Products and activity drive churn; tenure does not</h3>
<p class="lead">Germany's customers are no older than anyone else's, yet twice as many leave.</p>
<p>Median ages are 37, 38 and 37. Germany has slightly more 46-60-year-olds, the riskiest age group, but German churn is 1.5 to 2.5 times
higher <i>within every age band</i>. Whatever drives German churn, it is not age.</p>
{img("01_age_geo_churn.png", "Churn by age band and country")}
<p class="lead">A zero balance means two opposite things.</p>
<p>36% of customers hold exactly EUR 0, all in France and Spain. With one product, a zero balance is an empty account: 37% left. With two
products, the money sits in the other product: only 3% left. Germany has no zero balances at all, which suggests a different product or way of
recording accounts there.</p>
{img("02_balance_zero_inflation.png", "Balance distribution and churn by balance status")}
<p class="lead">Time with the bank does not build loyalty; activity does.</p>
<p>I expected long-standing customers to be safer. They are not: churn stays between 17% and 23% whether someone has been with the bank
for one year or ten. What does separate people, at every tenure, is activity. Inactive customers leave about twice as often.</p>
{img("03_tenure_paradox.png", "Churn by tenure split by activity")}
<p class="lead">Two products is the sweet spot.</p>
<p>Churn is 27.7% with one product, 7.6% with two, 83% with three and 100% with four. Only 3.3% of customers hold three or more, yet they are
13.7% of everyone who left. The pattern holds in every age group.</p>
{img("04_products_churn.png", "Churn by number of products")}
<div class="so"><b>What this means for the bank.</b> Moving customers from one product to two is the biggest opportunity, and pushing them to
three does harm. Activity, not tenure, is the thing to watch. Germany looks like a market problem (pricing, competition, product) rather than a
demographic one, and a zero balance only matters when the customer has nothing else with the bank.</div>

<h3><span class="no">1.3 Transaction behaviour (Dataset B, on its own)</span>Cardholders differ in how they spend, and fraud is no stand-in for churn</h3>
<p>1.3 million transactions from 983 US cards over 18 months, in dollars. I used legitimate spending only.</p>
<p class="lead">The categories that bring in money are not the ones people use most often.</p>
<p>In-store grocery takes the most money (16% of spend) but is third by number of transactions. Fuel and transport is used most often but is
third by spend. Travel is 11th by spend and last by frequency. So a rewards programme built to create a daily habit would reward fuel and
groceries, while one built to grow spend would reward groceries and shopping.</p>
{img("05_category_volume_vs_frequency.png", "Category share of spend vs transactions")}
<p class="lead">Four cohorts, split by how often and how much people spend.</p>
<p>I split cardholders at 72 transactions a month and $44 per transaction. The simulator produces six fixed frequency levels, so these natural
gaps are cleaner than medians, which would split one cluster in half. The low-frequency cohorts are about ten years older (median 53 against 41-46).
The scatter chart is in Appendix C.</p>
{table(coh_main)}
<p class="lead">Fraud is rare per transaction but common per person.</p>
<p>0.58% of transactions are fraud (1 in 173), yet 76% of genuine cardholders have had at least one. Using fraud as a stand-in for churn would fail in four ways:</p>
<ul>
<li><b>Too rare:</b> a model that always says "no" would be 99.4% accurate and useless.</li>
<li><b>Wrong thing:</b> fraud happens <i>to</i> a customer; churn is a choice the customer makes.</li>
<li><b>False leavers:</b> the 75 fraud-only cards are the only ones that go quiet early, so they would be counted as lost customers.</li>
<li><b>Wrong people:</b> fraud clusters in large online night-time spending, not among the older, inactive customers who actually leave.</li></ul>
<p>Fraud could still <i>cause</i> churn through a bad experience. That is worth testing, not assuming.</p>

<h3><span class="no">1.4 Cross-dataset synthesis</span>Matching card data to bank customers by look-alikes adds nothing</h3>
<div class="box"><b>In short:</b> I matched 99.6% of bank customers to a similar cardholder, but the matched behaviour did not help identify who
leaves. Everything it seemed to show was already in the age, gender and income used for the match.</div>
<p class="lead">How I matched.</p>
<p>The datasets share no customer ID, and geography does not overlap (B is US-only). So each bank customer gets a "twin" picked at random from
cardholders of the same gender, age band and income quintile (salary rank in A, card-spend rank in B). I repeated the match 100 times so no
single lucky draw drives the result.</p>
<p class="lead">How good is the match?</p>
<p>Coverage is strong: 99.56% of customers matched on all three keys, and the matched group looks like the whole bank. But whether a twin
behaves like the real customer cannot be checked without a shared ID, and using spend rank for income rank is an untested assumption.</p>
<p class="lead">Do churners' twins behave differently?</p>
<p>At first sight, yes. But compare churners and stayers of the same gender, age and income, and every difference disappears. Adding the
matched behaviour to a churn model that already knows age, gender and income does not improve it (prediction score 0.721 before, 0.719 after).</p>
<p>Real data tells a different story. In BankChurners, where card behaviour and churn belong to the same customer, churners make 39% fewer
transactions, and their activity is already falling in the months before they leave.</p>
<p>I hoped the card data would add a behavioural signal. It did not, and I think showing that clearly is more useful than forcing a result.
The bank cannot borrow behaviour from look-alikes; it needs its own customers' transaction histories, which the Engagement Momentum measure in 4.2 would collect.</p>
<p class="small">Validation chart and tables: Appendix C.2. Matched features appear only as description in Appendix D and drive no decision.</p>

<h2>2. Segmentation, benchmarking &amp; insight</h2>

<h3><span class="no">2.1 Customer segmentation</span>Four segments: the highest churn rate and the biggest revenue loss are in different places</h3>
<p>I built four segments from the drivers in section 1, each tied to a different need and a different fix. Customers are assigned in order, so
everyone sits in exactly one, and the rules are simple enough to write in SQL. I chose rules over clustering because clustering split customers
on balance and country rather than on why they leave.</p>
{table(seg_main)}
<p class="small">Lost per year = churned customers &times; EUR 350. At risk next year = current customers &times; segment churn rate &times; EUR 350.
Full profiles (gender, products, card ownership and matched card behaviour) are in Appendix D.</p>
{img("08_segments.png", "Segments: churn and revenue")}
<p>If you only looked at churn rates you would start with the two small high-churn segments. The money says otherwise: single-product customers lose
the bank more than both of them together, which is why they get the main A/B test and the two small segments get targeted fixes.</p>
<p class="lead">What each segment needs, and how to test it.</p>
<ol>
<li><b>Over-sold (3+ products): 86% churn.</b> They hold more than they use. <i>Test:</i> a product review that consolidates them to what they
use cuts 6-month churn by at least 10 points. Only 46 are still customers, so people join the test when they open a third product.</li>
<li><b>Dormant 46+: 67% churn.</b> Their needs (pensions, savings) grow while their use of the bank fades. <i>Test:</i> a relationship-manager
call with a life-stage offer within 30 days of going inactive cuts 6-month churn by at least 10 points. People join when they go inactive.</li>
<li><b>Single-product: 21% churn, the largest loss.</b> One account with nothing attached is easy to leave. <i>Test:</i> one well-matched
second product cuts 12-month churn by at least 2 points. This is the full A/B test in 4.3.</li>
<li><b>Two-product: 6% churn.</b> The healthiest customers. <i>Test:</i> leaving them out of third-product campaigns keeps churn at or
below 6%, while a group that gets normal cross-selling rises. This shows whether a third product really causes the jump.</li></ol>

<h3><span class="no">2.2 Cross-industry benchmark (Telco: 7,043 customers, 26.5% churn)</span>Telecoms shows what the bank is missing: commitment, autopay and usage data</h3>
{img("09_telco_benchmark.png", "Telco vs bank benchmark")}
<p class="lead">Do the same predictors hold? Mostly not.</p>
<ul><li><b>Tenure</b> matters hugely in telco (53% churn in the first 6 months, 9.5% after 4 years) and not at all in the bank.</li>
<li><b>Contract length</b> splits telco churn fifteen-fold (42.7% month-to-month, 2.8% two-year). The bank has no commitment mechanism.</li>
<li><b>Product count</b> works in opposite directions: more telco services mean less churn, while 3+ bank products mean more. That is the
strongest outside sign that the bank's extra products were sold rather than chosen.</li></ul>
<p class="lead">A telco driver with no bank equivalent: how customers pay.</p>
<p>Telco customers on automatic payment churn at 15-17%, those paying by electronic cheque at 45%. Autopay shows the account is wired into
the customer's finances. The bank does not record whether it is a customer's main bank. <b>Product gap:</b> a "make us your main account"
journey that moves salary and direct debits, plus a flag to track it.</p>
<p class="lead">A metric the bank tracks that telco should: activity.</p>
<p>Inactive bank customers churn at 26.9% against 14.3%. Telco records what customers bought, not how much they use it, so it cannot tell
its month-to-month leavers (42.7% churn) from its stayers in advance.</p>

<h2>3. SQL</h2>
<p>All four queries are in <code>sql/queries.sql</code>, written with CTEs and commented assumptions. They return identical results on SQLite and DuckDB.</p>
<p><b>Q1. German women aged 46-60 churn the most (69%).</b> Six of the ten highest-churn groups are aged 46-60. ("60+" means 61 and over, so the bands do not overlap.)</p>
{table(q1d)}
<p><b>Q2. Zero-balance customers churn least</b> (0.68 times the bank average), because most hold a second product. The small Low cohort (75 customers) churns most, at 1.70 times.</p>
{table(q2d)}
<p><b>Q3. A credit card only helps customers who use the bank.</b> Overall, card holders churn the same as everyone else (20.2% against 20.8%).
Among active customers, card holders churn 3 points less; among inactive ones there is no difference (interaction test p = {dm['q3_interaction_p']:.3f}).
So card <i>use</i> matters, not card <i>ownership</i>.</p>
{table(q3d)}
<p><b>Q4. A simple six-factor score separates leavers from stayers well.</b> Weights: age band 0.30, products 0.25, inactive 0.20, Germany 0.15, female 0.05, low credit score 0.05.
The top tenth by score churned at 72%, the bottom tenth at 2%, and it holds up on customers it was not tuned on (Appendix C.3).
Each tier is labelled with the share of past customers in that score band who left. The 200 highest-scoring current customers are
{q4_tiers['Critical']} Critical, {q4_tiers['High']} High and {q4_tiers['Medium']} Medium.</p>
{table(q4_cal_t)}<p class="cap">The five highest-risk current customers (full list of 200 from the query)</p>{table(q4d)}

<h2 class="pb">4. Product strategy &amp; recommendations</h2>

<h3><span class="no">4.1 Root-cause hypotheses</span>Three root causes, each with a competing explanation</h3>
<p>Each cause rests on a simple comparison, re-checked with a model that holds the other factors equal (Appendix B). They are hypotheses:
one snapshot shows what goes together, not what causes what.</p>
<p class="lead">1. Product fit</p>
<p>Customers who hold one product are <b>265% more likely to churn</b> than two-product customers (27.7% against 7.6%), because a single
account with nothing attached is easy to move.</p>
<p><i>Evidence:</i> the gap holds in every age band and every country, and with other factors held equal one product still means
{ORp("1 product")}. <i>Alternative:</i> cause and effect may run the other way, if customers already leaving change their products. The A/B test in 4.3 can separate the two.</p>
<p class="lead">2. Mid-life disengagement</p>
<p>Inactive customers aged 46+ are <b>4.5 times as likely to churn</b> as everyone else (69.8% against 15.6%), because their financial needs
grow while their relationship with the bank goes quiet.</p>
<p><i>Evidence:</i> inactivity doubles churn at every tenure, and with other factors held equal it means {ORp("Inactive")}, rising further from 46.
<i>Alternative:</i> "inactive" may be recorded after the customer has started to leave, a symptom rather than a cause. The bank does not document how the flag is set.</p>
<p class="lead">3. The German market</p>
<p>German customers are <b>101% more likely to churn</b> than French customers (32.4% against 16.2%), because they hold large deposits
(EUR 120k on average) in a competitive market and move them for a better rate.</p>
<p><i>Evidence:</i> the gap holds at the same product count and among active customers; with other factors held equal Germany means
{ORp("Germany")}. <i>Alternative:</i> Germany has no zero balances at all, so it may run a different product or data pipeline, and part of the gap could be how accounts are defined.</p>

<h3><span class="no">4.2 Metric design</span>Three early-warning measures to replace "we find out when they leave"</h3>
<p>Exited only tells the bank a customer has gone. Each measure below moves earlier and tracks one of the three actions at the top of this report.</p>
{metrics_html}

<h3><span class="no">4.3 A/B test design</span>Testing a second-product offer for single-product customers</h3>
<ul>
<li><b>Hypothesis.</b> H0: 12-month churn is the same for treatment and control. H1: it differs (two-sided). The effect to detect is a 2-point fall from 20.4%.</li>
<li><b>Treatment.</b> One fee-free offer of a second product the customer does not already hold, chosen by their current products, a suitability
check and their consent. 70% already have a credit card, so the default offer is a savings pot. Control: business as usual.</li>
<li><b>Who and how.</b> Current single-product customers, excluding the dormant 46+ segment (own test) and anyone in another campaign.
Randomised by customer, balanced by country, age band and zero balance. Control customers are blocked from the offer on every channel.
If the bank has household IDs, whole households are assigned together; this data has none.</li>
<li><b>Metrics.</b> Primary: 12-month churn. Secondary: take-up, 90-day Engagement Momentum. Guardrails: moves to 3+ products, complaints,
cancellations within 90 days, opt-outs and cost per retained customer.</li>
</ul>
<p><b>Sample size</b>, two-sided test of two proportions with a 20.4% baseline and a 2-point target:</p>
<pre>n per arm = [ z(1-alpha/2) * sqrt(2 * p_bar * (1 - p_bar)) + z(1-beta) * sqrt(p1*(1-p1) + p2*(1-p2)) ]^2
            / (p1 - p2)^2

p1 = 0.204  baseline churn (bank)          p2 = 0.184  baseline minus the 2-pt minimum detectable effect
p_bar = (p1 + p2) / 2 = 0.194               alpha = 0.05  -> z(0.975) = 1.960   (95% confidence)
power = 0.80  -> z(0.80) = 0.842            1.960 * sqrt(2 * 0.194 * 0.806)          = 1.0961
                                            0.842 * sqrt(0.204*0.796 + 0.184*0.816)  = 0.4705
n = (1.0961 + 0.4705)^2 / 0.02^2 = 2.4543 / 0.0004 = 6,135.2  ->  6,136 per arm, 12,272 in total</pre>
<p><b>Sensitivity.</b> Using the segment's own churn rate ({s3.churn_rate:.2%}) needs {n_seg:,} per arm; using 27.7% (all single-product customers) needs {n_one:,}.</p>
<p><b>Is that many available?</b> Not in this file. Only <b>{s3_retained:,}</b> single-product customers are still with the bank, enough to
detect a {mde_avail * 100:.1f}-point fall, not 2. If this file is a sample of a larger bank, run the test on the full eligible base. If it is the
whole bank, either accept a {mde_avail * 100:.1f}-point target or decide on faster measures (take-up, Engagement Momentum) and use churn to confirm.</p>
<p><b>Is it worth it?</b> A 2-point fall keeps about {saved_customers:.0f} more customers per 10,000, worth EUR {saved_eur/1000:.1f}k a year. So the
offer must cost under about <b>EUR {breakeven:.0f} per customer</b>. Ship only if churn falls significantly, no guardrail is breached and the cost is below that.</p>
<p><b>Timeline.</b> Weeks 0-2: a 1% pilot to check the plumbing. Weeks 2-8: enrolment. Months 2-14: a 12-month observation window, read once at the
end. Guardrails are reviewed monthly. If it works, roll out one country at a time, keeping 5% back to see how long the effect lasts.</p>
<p><b>Risk.</b> This is a cross-sell, and over-selling (3+ products) already ends in 86% churn. Mis-selling would also raise EU suitability issues.
Safeguards: fee-free products only, a suitability and consent check, an easy cooling-off option, and a hard stop at two products.</p>

<h2>What I'd look at next</h2>
<p>If I had another week, these are the questions I would take to the data and product teams first:</p>
<ol>
<li><b>How is "active" defined, and when is it set?</b> Root cause 2 depends on it. If the flag is updated after customers start leaving, it is a symptom, not a warning.</li>
<li><b>Why does Germany have no zero balances?</b> If German accounts are a different product or come through a different pipeline, part of the German gap is about definitions, not customers.</li>
<li><b>Can we get a second snapshot?</b> The risk score has only been checked against past churn. A later snapshot would show whether it predicts who leaves next.</li>
<li><b>What would it take to start collecting transaction histories?</b> Every early-warning idea here depends on it, and the BankChurners data suggests it is the strongest signal available.</li></ol>

<h2>Limitations</h2>
<ul class="small"><li>One snapshot shows association, not causation. Each root cause has a competing explanation, and 4.3 tests the most important one.</li>
<li>Dataset B is simulated US data; no conclusion here rests on the matched behaviour from 1.4.</li>
<li>How and when the activity flag is set is undocumented, and Germany's missing zero balances may reflect how accounts are defined.</li>
<li>BankChurners is a different (US) card issuer: it supports "behaviour predicts churn", not exact effect sizes for this bank.</li>
<li>The 3+ product cliff does not replicate in BankChurners, where customers with 3 or more relationships churn less than average. Treat the over-selling finding as specific to this dataset until it is confirmed elsewhere.</li>
<li>The segment tests and the A/B test need more customers than this 10,000-customer file holds, hence event-triggered enrolment.</li></ul>

<h2>Sources</h2>
<ul class="small">
<li>Dataset A: Bank Customer Churn (bank_churn, 10,000 customers, two-sheet raw file plus clean copy). A public teaching dataset (a version of the Kaggle "Churn Modelling" data), probably synthetic; check its licence before reuse.</li>
<li>Dataset B: Kaggle, priyamchoksi/credit-card-transactions-dataset (simulated US card transactions, 2019-2020).</li>
<li>Dataset C: Kaggle, blastchar/telco-customer-churn (IBM sample data).</li>
<li>Cross-check data: Kaggle, sakshigoyal7/credit-card-customers (BankChurners.csv): real per-customer activity from a different, US card issuer, used only to cross-check findings, never merged.</li>
<li>Sample-size formula: Fleiss, Levin &amp; Paik, <i>Statistical Methods for Rates and Proportions</i> (3rd ed., Wiley, 2003), two-proportion test without continuity correction.</li>
<li>Mis-selling and suitability context: European Banking Authority, <i>Guidelines on product oversight and governance arrangements for retail banking products</i> (EBA/GL/2015/18).</li>
<li>No external industry benchmarks are quoted; every number comes from the four datasets.</li></ul>

<h2 class="pb">Appendix A - Data quality: missing values and full log</h2>
<p class="cap">Missing values per column (count and % of rows), including placeholders that hide a missing value</p>
{table(missing)}
<p class="cap">Full log: found &rarr; did &rarr; why</p>
{table(aud, cls="t audit")}

<h2 class="pb">Appendix B - Churn drivers with other factors held equal</h2>
<p class="small">Logistic regression on all 10,000 customers. An odds ratio above 1 raises churn, below 1 lowers it. Reference levels: age 31-45,
2 products, France, male, active, balance above 0, no card. Model fit: AUC {dm['auc_in_sample']:.2f} on the same customers and {dm['auc_cv5']:.2f}
with 5-fold cross-validation. 95% intervals from 500 bootstrap resamples. Code: <code>src/08_drivers_model.py</code>.</p>
{img("10_driver_odds_ratios.png", "Adjusted odds ratios")}
{table(or_t)}

<h2 class="pb">Appendix C - Technical notes</h2>
<h3><span class="no">C.1</span>Statistical tests behind Parts 1.2 and 1.3</h3>
{table(tests_t)}
<h3><span class="no">C.2</span>Join validation (1.4)</h3>
{img("07_join_validation.png", "Join validation")}
<p class="small">Coverage: 99.56% matched on gender &times; age band &times; income quintile; 0.44% (men 60+ in the top income quintile, absent from B)
fell back to gender &times; age. The median cell has 21 candidate twins; 0.9% of customers sit in cells with fewer than 5. Representativeness (enriched vs all customers):</p>
{table(rep_t)}
<p class="small">Churner minus non-churner gap in each matched feature, mean and 95% band over 100 draws, as joined and within matching cells:</p>
{table(ft_t)}
<p class="small">Churn-prediction AUC with 5-fold cross-validation: bank, join keys only {auc.auc[0]:.3f}; keys plus matched behaviour {auc.auc[1]:.3f};
BankChurners, demographics only {auc.auc[2]:.2f}; BankChurners, real behaviour {auc.auc[3]:.2f}.</p>
<h3><span class="no">C.3</span>Risk-score validation (Query 4)</h3>
<p class="small">The weights were set from churn rates on all 10,000 customers, so the full-sample AUC of {q4_val['auc_in_sample']:.3f} is in-sample.
On a stratified 30% holdout the fixed-weight score reaches {q4_val['auc_score_holdout']:.2f}, and a logistic regression on the same six features fitted on
the other 70% reaches {q4_val['auc_logit_same_features_holdout']:.2f}. Six round weights leave little room to overfit. Neither shows the score predicts
<i>future</i> churn, which needs a later snapshot. The top-200 list's lowest score is {q4_val['top200_min_score']:.2f}, so it contains no Low-tier customers.</p>
<h3><span class="no">C.4</span>Cardholder cohorts (1.3)</h3>
{img("06_cardholder_cohorts.png", "Cardholder cohorts")}
{table(coh)}

<h2 class="pb">Appendix D - Full segment profiles</h2>
<p class="small">The matched card-behaviour column comes from the look-alike join in 1.4. It is almost identical across segments, as expected,
so it is shown for completeness and drives no decision.</p>
{table(seg_t)}
</body></html>"""

open("report/retention_lab_report.html", "w", encoding="utf-8").write(html)
print("report html written; exec summary words:", wc)
