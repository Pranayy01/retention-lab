"""Rigour check for Section 4.1 - do the churn drivers survive when everything else is held fixed?

1. Univariate: churn rate, 95% Wilson CI, relative risk and chi-square p for each driver level.
2. Multivariate logistic regression (no penalty) with all drivers at once; odds ratios with
   95% bootstrap CIs (500 resamples). Reference levels: age 31-45, 2 products, France, male, active.
   Includes the age x inactivity interaction found in Section 1.
Outputs: data/processed/drivers_univariate.csv, drivers_odds_ratios.csv
"""
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

a = pd.read_csv("data/processed/bank_clean.csv")
a["AgeBand"] = pd.cut(a.Age, [17, 30, 45, 60, 120], labels=["18-30", "31-45", "46-60", "60+"]).astype(str)
a["Products"] = a.NumOfProducts.clip(upper=3).map({1: "1", 2: "2", 3: "3+"})
a["Inactive"] = 1 - a.IsActiveMember


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


rows = []
for var, ref in [("Products", "2"), ("AgeBand", "31-45"), ("Inactive", 0), ("Geography", "France"), ("Gender", "Male"),
                 ("HasCrCard", 0), ("has_zero_balance", 0)]:
    p = stats.chi2_contingency(pd.crosstab(a[var], a.Exited))[1]
    ref_rate = a.loc[a[var] == ref, "Exited"].mean()
    for lvl, g in a.groupby(var):
        lo, hi = wilson(g.Exited.sum(), len(g))
        rows.append(dict(driver=var, level=lvl, n=len(g), churn=g.Exited.mean(), ci_lo=lo, ci_hi=hi,
                         relative_risk=g.Exited.mean() / ref_rate, chi2_p=p, reference=str(lvl) == str(ref)))
uni = pd.DataFrame(rows)
uni.round(4).to_csv("data/processed/drivers_univariate.csv", index=False)

# ---------------- multivariate ----------------
X = pd.DataFrame({
    "Age 18-30": (a.AgeBand == "18-30"), "Age 46-60": (a.AgeBand == "46-60"), "Age 60+": (a.AgeBand == "60+"),
    "1 product": (a.Products == "1"), "3+ products": (a.Products == "3+"),
    "Inactive": a.Inactive == 1,
    "Inactive x age 46+": (a.Inactive == 1) & (a.Age >= 46),
    "Germany": a.Geography == "Germany", "Spain": a.Geography == "Spain",
    "Female": a.Gender == "Female", "Zero balance": a.has_zero_balance == 1, "Has credit card": a.HasCrCard == 1,
    "Tenure (+1 yr)": a.Tenure, "Credit score (+100)": a.CreditScore / 100, "Salary (+EUR 10k)": a.EstimatedSalary / 1e4,
}).astype(float)
y = a.Exited.values


def fit(Xm, ym):
    return LogisticRegression(penalty=None, max_iter=5000).fit(Xm, ym)


m = fit(X, y)
auc = roc_auc_score(y, m.predict_proba(X)[:, 1])
rng = np.random.default_rng(42)
boot = np.array([fit(X.iloc[idx], y[idx]).coef_[0] for idx in (rng.integers(0, len(a), len(a)) for _ in range(500))])
orr = pd.DataFrame({"feature": X.columns, "odds_ratio": np.exp(m.coef_[0]),
                    "ci_lo": np.exp(np.percentile(boot, 2.5, axis=0)), "ci_hi": np.exp(np.percentile(boot, 97.5, axis=0))})
orr["significant"] = (orr.ci_lo > 1) | (orr.ci_hi < 1)
orr.round(4).to_csv("data/processed/drivers_odds_ratios.csv", index=False)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from scipy.stats import chi2 as chi2_dist
from sklearn.metrics import log_loss
cv_auc = cross_val_score(LogisticRegression(penalty=None, max_iter=5000), X, y, scoring="roc_auc",
                         cv=StratifiedKFold(5, shuffle=True, random_state=42)).mean()
print(f"in-sample AUC {auc:.3f}; 5-fold cross-validated AUC {cv_auc:.3f}")

# SQL Q3 follow-up: is the card effect really different for active vs inactive customers?
# Likelihood-ratio test of the card x activity interaction (the subgroup p-values alone cannot show this).
def loglik(Xm):
    mm = fit(Xm, y)
    return -log_loss(y, mm.predict_proba(Xm)[:, 1], normalize=False)
base = np.c_[a.HasCrCard, a.IsActiveMember]
lr_stat = 2 * (loglik(np.c_[base, a.HasCrCard * a.IsActiveMember]) - loglik(base))
q3_p = chi2_dist.sf(lr_stat, 1)
print(f"Q3 card x activity interaction: LR = {lr_stat:.2f}, p = {q3_p:.4f}")
import json
json.dump({"auc_in_sample": auc, "auc_cv5": cv_auc, "q3_interaction_lr": lr_stat, "q3_interaction_p": q3_p},
          open("data/processed/drivers_model_stats.json", "w"), indent=1)
print(orr.round(3).to_string(index=False))
print(uni[uni.driver.isin(['Products', 'Inactive', 'Geography'])].round(3).to_string(index=False))
