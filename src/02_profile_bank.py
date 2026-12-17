"""Section 1.2 - Demographic & behavioural profiling of Dataset A (statistics only; charts in 09_charts.py).
Output: data/processed/profile_stats.json - every number quoted in report section 1.2.
"""
import json
import pandas as pd
import numpy as np
from scipy import stats

b = pd.read_csv("data/processed/bank_clean.csv")
b["AgeBand"] = pd.cut(b.Age, [17, 30, 45, 60, 120], labels=["18-30", "31-45", "46-60", "60+"]).astype(str)
out = {"churn_rate": b.Exited.mean()}

# ---- Age x Geography: is the AGE DISTRIBUTION different by country? ----
geos = ["France", "Germany", "Spain"]
out["age_by_geo"] = b.groupby("Geography").Age.agg(["mean", "median", "std"]).round(2).to_dict("index")
out["age_kruskal_p"] = stats.kruskal(*[b[b.Geography == g].Age for g in geos]).pvalue
out["age_ks"] = {f"{x}-{y}": dict(D=stats.ks_2samp(b[b.Geography == x].Age, b[b.Geography == y].Age).statistic,
                                  p=stats.ks_2samp(b[b.Geography == x].Age, b[b.Geography == y].Age).pvalue)
                 for x, y in [("France", "Germany"), ("France", "Spain"), ("Germany", "Spain")]}
out["ageband_share_by_geo"] = pd.crosstab(b.AgeBand, b.Geography, normalize="columns").round(3).to_dict()
out["ageband_geo_chi2_p"] = stats.chi2_contingency(pd.crosstab(b.AgeBand, b.Geography))[1]
out["churn_by_ageband_geo"] = pd.crosstab(b.AgeBand, b.Geography, values=b.Exited, aggfunc="mean").round(3).to_dict()
out["churn_by_geo"] = b.groupby("Geography").Exited.mean().round(4).to_dict()

# ---- Balance zero-inflation ----
fs = b[b.Geography != "Germany"]
pos = b[b.Balance > 0].Balance
out["balance"] = dict(
    zero_share=(b.Balance == 0).mean(), zero_n=int((b.Balance == 0).sum()),
    zero_share_by_geo=b.groupby("Geography").has_zero_balance.mean().round(3).to_dict(),
    positive_median=pos.median(), positive_skew=stats.skew(pos),
    zero_two_product_share=(b[b.Balance == 0].NumOfProducts == 2).mean(),
    churn_zero_vs_pos_FR_ES={"zero": fs[fs.Balance == 0].Exited.mean(), "positive": fs[fs.Balance > 0].Exited.mean()},
    churn_by_products_x_zero_FR_ES=pd.crosstab(fs.NumOfProducts.clip(upper=3), fs.has_zero_balance,
                                               values=fs.Exited, aggfunc="mean").round(3).to_dict())

# ---- Tenure: linear? ----
out["tenure"] = dict(
    spearman_rho=stats.spearmanr(b.Tenure, b.Exited).statistic, spearman_p=stats.spearmanr(b.Tenure, b.Exited).pvalue,
    chi2_independence_p=stats.chi2_contingency(pd.crosstab(b.Tenure, b.Exited))[1],
    churn_by_year=b.groupby("Tenure").Exited.mean().round(3).to_dict(),
    churn_by_year_x_active=pd.crosstab(b.Tenure, b.IsActiveMember, values=b.Exited, aggfunc="mean").round(3).to_dict())

# ---- Products ----
p = b.groupby("NumOfProducts").Exited.agg(["size", "mean"])
out["products"] = dict(share_3plus=(b.NumOfProducts >= 3).mean(),
                       churners_share_3plus=b[b.NumOfProducts >= 3].Exited.sum() / b.Exited.sum(),
                       by_count={int(k): dict(n=int(r["size"]), share=r["size"] / len(b), churn=r["mean"]) for k, r in p.iterrows()},
                       one_vs_two_by_ageband={ab: dict(one=g[g.NumOfProducts == 1].Exited.mean(), two=g[g.NumOfProducts == 2].Exited.mean())
                                              for ab, g in b.groupby("AgeBand")})

json.dump(out, open("data/processed/profile_stats.json", "w"), indent=1, default=float)
print(json.dumps({k: out[k] for k in ["age_by_geo", "age_kruskal_p", "ageband_geo_chi2_p", "tenure"]}, indent=1, default=float)[:1500])
