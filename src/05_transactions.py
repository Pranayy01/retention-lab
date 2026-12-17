"""Section 1.3 (charts: src/09_charts.py) - Dataset B on its own (before any join).
Spend volume vs frequency by category; 2-D behavioural cohorts; fraud rate.
Legit spend analyses exclude fraud transactions and the 75 pure-fraud cards.
"""
import pandas as pd
import numpy as np
from scipy.stats import spearmanr

t = pd.read_parquet("data/processed/b_txn.parquet")
legit = t[(t.is_fraud == 0) & (t.pure_fraud_card == 0)]

# ---------- categories: volume vs frequency ----------
k = legit.groupby("category").agg(spend=("amt", "sum"), n=("amt", "size"), median_amt=("amt", "median"))
k["spend_share"], k["txn_share"] = k.spend / k.spend.sum(), k.n / k.n.sum()
k["rank_spend"], k["rank_freq"] = k.spend.rank(ascending=False).astype(int), k.n.rank(ascending=False).astype(int)
k = k.sort_values("spend")
k.round(4).to_csv("data/processed/b_categories.csv")
rho = spearmanr(k.spend, k.n).statistic
print(f"category rank agreement spend vs frequency: Spearman {rho:.2f}")


# ---------- behavioural cohorts: frequency x ticket size ----------
ch = pd.read_csv("data/processed/b_cardholders.csv")
# Cut-offs sit in the NATURAL GAPS, not at the medians: frequency comes in 6 discrete simulator levels
# (~29/58/87/116/145/174 per month) and the median (86) would split the 87-level cluster at random.
# 72 falls in the empty gap between the 58 and 87 levels; $44 is the trough of the ticket-size histogram.
f_cut, v_cut = 72, 44
ch["cohort"] = np.select(
    [(ch.txn_per_month >= f_cut) & (ch.median_txn < v_cut),
     (ch.txn_per_month >= f_cut) & (ch.median_txn >= v_cut),
     (ch.txn_per_month < f_cut) & (ch.median_txn >= v_cut)],
    ["Everyday small-ticket", "Heavy all-rounder", "Occasional big-ticket"], "Light & low-value")
prof = ch.groupby("cohort").agg(
    cardholders=("cc_num", "size"), txn_per_month=("txn_per_month", "median"), median_txn=("median_txn", "median"),
    annual_spend=("annual_spend", "median"), age=("age", "median"), online_share=("online_share", "median"),
    any_fraud=("any_fraud", "mean"), fraud_exposure=("fraud_exposure", "mean"))
prof.round(3).to_csv("data/processed/b_cohorts.csv")
ch.to_csv("data/processed/b_cardholders.csv", index=False)
print(prof.round(2).to_string())


# ---------- fraud ----------
print(f"fraud rate all txns {t.is_fraud.mean():.3%}; genuine cards {t[t.pure_fraud_card == 0].is_fraud.mean():.3%}; "
      f"cardholders with >=1 fraud {ch.any_fraud.mean():.1%}; fraud share of USD {t[t.is_fraud == 1].amt.sum() / t.amt.sum():.1%}")
