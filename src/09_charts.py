"""All report charts, drawn from data/processed only (run after scripts 01-08).
Every chart: title + subtitle, labelled axes, one-sentence 'Takeaway' caption (so no chart is left uninterpreted).
"""
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from style import (BLUE, ORANGE, GREEN, YELLOW, GREY, GREY_LIGHT, INK, INK2, GEO_C,
                   header, caption, value_grid, pct_axis)

P = "data/processed/"
bank = pd.read_csv(P + "bank_clean.csv")
OVERALL = bank.Exited.mean()
st = json.load(open(P + "profile_stats.json"))
GEOS = ["France", "Germany", "Spain"]


def save(fig, name):
    fig.savefig(f"charts/{name}")
    plt.close(fig)
    print("wrote", name)


def bar_labels(ax, xs, vals, fmt="{:.0%}", dy=1.2, size=8.5, color=INK, weight="normal"):
    for x, v in zip(xs, vals):
        ax.text(x, v * 100 + dy, fmt.format(v), ha="center", va="bottom", fontsize=size, color=color, fontweight=weight)


# ===================== 01 Age x Geography =====================
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1, 1.25], "wspace": 0.22})
bins = np.arange(18, 94, 3)
for g in GEOS:
    ages = bank[bank.Geography == g].Age
    h, e = np.histogram(ages, bins=bins)
    a1.step(e[:-1], h / h.sum() * 100, where="post", color=GEO_C[g], lw=2, label=f"{g} (median {ages.median():.0f})")
a1.set(title="Age distribution by country", xlabel="Age (years)", ylabel="Share of country's customers", xlim=(18, 90))
pct_axis(a1); value_grid(a1); a1.legend(loc="upper right")
ct = pd.DataFrame(st["churn_by_ageband_geo"]).loc[["18-30", "31-45", "46-60", "60+"]]
w = 0.26
for i, g in enumerate(GEOS):
    x = np.arange(4) + (i - 1) * w
    a2.bar(x, ct[g] * 100, w - 0.03, color=GEO_C[g], label=g, zorder=2)
    bar_labels(a2, x, ct[g], dy=1, size=7.8, color=INK2)
a2.axhline(OVERALL * 100, color=INK2, ls=(0, (4, 3)), lw=1)
a2.text(-0.42, OVERALL * 100 + 1.2, f"bank average {OVERALL:.1%}", fontsize=8, color=INK2)
a2.set_xticks(range(4), ["18-30", "31-45", "46-60", "60+"])
a2.set(title="Churn rate by age band and country", xlabel="Age band (years)", ylabel="Churn rate", ylim=(0, 76))
pct_axis(a2); value_grid(a2); a2.legend(ncol=3, loc="upper left")
ks = st["age_ks"]["France-Germany"]["D"]
header(fig, "Country barely changes who the customers are, but it doubles how many leave",
       "The three countries have almost the same age profile, yet German churn is 1.5-2.5x higher in every age band")
caption(fig, "German customers are about the same age as everyone else's, so age cannot explain why twice as many of them leave; "
             "in every country the 46-60 age group is the most likely to go.")
save(fig, "01_age_geo_churn.png")

# ===================== 02 Balance zero-inflation =====================
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.1, 1], "wspace": 0.22})
pos = bank[bank.Balance > 0].Balance / 1000
a1.hist(pos, bins=np.arange(0, 255, 5), color="#9cc3ef", edgecolor="white", lw=0.5, zorder=2, label="Balance > 0")
zero_n = int((bank.Balance == 0).sum())
a1.bar(1.5, zero_n, 5, color=BLUE, zorder=3, label="Balance = 0")
a1.annotate(f"{zero_n:,} customers ({zero_n / len(bank):.0%}) hold exactly EUR 0\nall of them in France & Spain; none in Germany",
            xy=(4, zero_n * 0.96), xytext=(40, zero_n * 0.8), fontsize=8.8, color=INK,
            arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1))
a1.text(175, 520, f"positive balances: median\nEUR {pos.median():.0f}k, near-symmetric", fontsize=8.5, color=INK2)
a1.set(title="Distribution of account balance", xlabel="Account balance (EUR thousands)", ylabel="Number of customers")
value_grid(a1)
z = pd.DataFrame(st["balance"]["churn_by_products_x_zero_FR_ES"])
z.index = z.index.astype(int)
x = np.arange(3)
for j, (col, lab, c) in enumerate([("0", "Balance > 0", GREY), ("1", "Balance = 0", BLUE)]):
    xx = x + (j - 0.5) * 0.36
    a2.bar(xx, z[col] * 100, 0.33, color=c, label=lab, zorder=2)
    bar_labels(a2, xx, z[col], dy=1.5, size=8.5)
a2.annotate("empty single-\nproduct shell", xy=(0.37, 33), xytext=(0.6, 58), fontsize=8.5, color=ORANGE, fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1))
a2.annotate("money held in\nthe 2nd product", xy=(1.37, 3), xytext=(0.98, 47), fontsize=8.5, color=GREEN, fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=1))
a2.set_xticks(x, ["1 product", "2 products", "3+ products"])
a2.set(title="Churn by balance status (France & Spain only)", xlabel="Products held", ylabel="Churn rate", ylim=(0, 112))
pct_axis(a2); value_grid(a2); a2.legend(loc="upper left")
header(fig, "36% of customers hold a zero balance, and it means two opposite things",
       "Zero-balance customers churn less on average (13.8% vs 18.7%), but only because most of them hold a second product")
caption(fig, "A zero balance with one product is an empty shell (37% churn), while a zero balance with two products is a "
             "customer keeping their money in the other product (3% churn), so averaging them hides both.")
save(fig, "02_balance_zero_inflation.png")

# ===================== 03 Tenure =====================
t = pd.DataFrame(st["tenure"]["churn_by_year_x_active"]); t.index = t.index.astype(int)
t_all = pd.Series(st["tenure"]["churn_by_year"]); t_all.index = t_all.index.astype(int)
fig, ax = plt.subplots(figsize=(9.5, 4.8))
ax.fill_between(t.index, t["1"] * 100, t["0"] * 100, color=ORANGE, alpha=0.08, lw=0)
ax.plot(t.index, t["0"] * 100, color=ORANGE, lw=2.4, marker="o", ms=6, mec="white", mew=1.2)
ax.plot(t_all.index, t_all * 100, color=GREY, lw=1.6, ls=(0, (4, 3)), marker="o", ms=4, mec="white")
ax.plot(t.index, t["1"] * 100, color=BLUE, lw=2.4, marker="o", ms=6, mec="white", mew=1.2)
for s, c, lab in [(t["0"], ORANGE, "Inactive members"), (t_all, INK2, "All customers"), (t["1"], BLUE, "Active members")]:
    ax.text(10.3, s.iloc[-1] * 100, lab, va="center", fontsize=9, color=c, fontweight="bold")
ax.text(5, 6, "Shaded band = activity gap: about 12 points at every tenure", ha="center", va="center",
        fontsize=9, color=ORANGE)
ax.set(xlabel="Tenure (years with the bank)", ylabel="Churn rate", ylim=(0, 35), xlim=(-0.3, 12.2), xticks=range(11))
pct_axis(ax); value_grid(ax)
rho, p = st["tenure"]["spearman_rho"], st["tenure"]["chi2_independence_p"]
header(fig, "Time with the bank does not build loyalty; activity does",
       f"Churn by years with the bank, split by activity; tenure shows no trend in either direction (statistical test: p = {p:.2f})")
caption(fig, "Churn stays between 17% and 23% whatever the tenure, but inactive customers leave about twice as often as active ones "
             "at every tenure.")
save(fig, "03_tenure_paradox.png")

# ===================== 04 Products =====================
pr = pd.DataFrame(st["products"]["by_count"]).T; pr.index = pr.index.astype(int)
fig, ax = plt.subplots(figsize=(9.5, 4.9))
cols = [BLUE, GREEN, ORANGE, ORANGE]
ax.bar(pr.index, pr.churn * 100, 0.62, color=cols, zorder=2)
for k, r in pr.iterrows():
    ax.text(k, r.churn * 100 + 2, f"{r.churn:.0%}", ha="center", fontsize=13, fontweight="bold", color=INK)
ax.axhline(OVERALL * 100, color=INK2, ls=(0, (4, 3)), lw=1)
ax.text(2, 16.5, f"bank average {OVERALL:.1%}", ha="center", fontsize=8, color=INK2)
ax.set(xlabel="Number of products held", ylabel="Churn rate", ylim=(0, 112), xlim=(0.5, 4.5))
ax.set_xticks(pr.index, [f"{k} product{'s' if k > 1 else ''}\nn={int(r.n):,} ({r.share:.1%})" for k, r in pr.iterrows()])
pct_axis(ax); value_grid(ax)
header(fig, "Churn is U-shaped in product holding: two is the sweet spot",
       f"Only {st['products']['share_3plus']:.1%} of customers hold 3+ products, yet they are "
       f"{st['products']['churners_share_3plus']:.0%} of all churners")
caption(fig, "Two-product customers churn at 8% against 28% for one product, while 3 or more products ends in 83-100% churn, "
             "a broken relationship rather than deeper engagement.")
save(fig, "04_products_churn.png")

# ===================== 05 Categories (dumbbell) =====================
k = pd.read_csv(P + "b_categories.csv").sort_values("spend_share")
fig, ax = plt.subplots(figsize=(10, 5.6))
y = np.arange(len(k))
ax.hlines(y, k.spend_share * 100, k.txn_share * 100, color=GREY_LIGHT, lw=5, zorder=1)
ax.scatter(k.spend_share * 100, y, s=70, color=BLUE, zorder=3, label="Share of spend (USD)", edgecolor="white", lw=1)
ax.scatter(k.txn_share * 100, y, s=70, color=ORANGE, zorder=3, label="Share of transactions", edgecolor="white", lw=1)
ax.set_yticks(y, [c.replace("_", " ") for c in k.category])
for yi, (_, r) in zip(y, k.iterrows()):
    ax.text(17.3, yi, f"#{int(r.rank_spend)}", va="center", ha="center", fontsize=8.5, color=BLUE)
    ax.text(18.6, yi, f"#{int(r.rank_freq)}", va="center", ha="center", fontsize=8.5, color=ORANGE)
ax.text(17.3, len(k) - 0.2, "spend\nrank", ha="center", va="bottom", fontsize=8, color=BLUE, fontweight="bold")
ax.text(18.6, len(k) - 0.2, "freq.\nrank", ha="center", va="bottom", fontsize=8, color=ORANGE, fontweight="bold")
ax.set(xlabel="Share of legitimate card activity", ylabel="Merchant category", xlim=(0, 19.4), ylim=(-0.7, len(k) + 0.6))
ax.set_xticks(range(0, 18, 2))
pct_axis(ax, "x"); value_grid(ax, "x")
ax.legend(loc="lower right", bbox_to_anchor=(0.78, 0.0))
header(fig, "The categories that drive spend are not the ones that drive frequency",
       "1.2M legitimate transactions from 908 genuine cardholders; the two rankings broadly agree, but not at the top")
caption(fig, "In-store grocery leads spend (16%) but fuel and transport leads frequency, and travel is 11th by spend yet last "
             "by frequency, so rewards built on volume and on habit would target different categories.")
save(fig, "05_category_volume_vs_frequency.png")

# ===================== 06 Cohorts =====================
ch = pd.read_csv(P + "b_cardholders.csv")
coh = pd.read_csv(P + "b_cohorts.csv").set_index("cohort")
F, V = 72, 44
fig, ax = plt.subplots(figsize=(10, 5.6))
xmax, ymin, ymax = 185, 15, 82
quad = {"Light & low-value": (15, ymin, F, V, GREY), "Occasional big-ticket": (15, V, F, ymax, YELLOW),
        "Everyday small-ticket": (F, ymin, xmax, V, BLUE), "Heavy all-rounder": (F, V, xmax, ymax, GREEN)}
for name, (x0, y0, x1, y1, c) in quad.items():
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color=c, alpha=0.08, lw=0, zorder=0))
ax.scatter(ch.txn_per_month, ch.median_txn, s=14, color="#2b4c7e", alpha=0.55, edgecolor="white", lw=0.3, zorder=2)
ax.axvline(F, color=INK2, ls=(0, (4, 3)), lw=1); ax.axhline(V, color=INK2, ls=(0, (4, 3)), lw=1)
pos = {"Light & low-value": (0.015, 0.03, "left", "bottom"), "Occasional big-ticket": (0.015, 0.97, "left", "top"),
       "Everyday small-ticket": (0.985, 0.03, "right", "bottom"), "Heavy all-rounder": (0.985, 0.97, "right", "top")}
for name, (xx, yy, ha, va) in pos.items():
    r = coh.loc[name]
    ax.text(xx, yy, f"{name}\n{int(r.cardholders)} cardholders · median age {r.age:.0f}\nspend ${r.annual_spend / 1000:.0f}k / yr",
            transform=ax.transAxes, ha=ha, va=va, fontsize=8.6, color=INK, linespacing=1.35,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=quad[name][4], lw=1.2, alpha=0.95))
ax.set(xlabel="Transactions per month", ylabel="Median transaction value (USD)", xlim=(15, xmax), ylim=(ymin, ymax))
value_grid(ax, "both")
header(fig, "Four behavioural cohorts: how often they shop x how much they spend each time",
       f"Cut in the natural gaps ({F} txns/month, ${V}); frequency comes in six simulated tiers, so median splits would be arbitrary")
caption(fig, "The two low-frequency cohorts are about 10 years older (median age 53 vs 41-46), the same age gradient that "
             "drives bank churn, which is why a join on age can make card behaviour look predictive when it is really age.")
save(fig, "06_cardholder_cohorts.png")

# ===================== 07 Join validation =====================
ft = pd.read_csv(P + "join_feature_tests.csv").set_index("feature")
auc = pd.read_csv(P + "join_auc.csv")
b18 = ch[ch.age >= 18]
names = {"online_share": "Online share", "fraud_exposure": "Fraud exposure", "merchant_diversity": "Merchant diversity",
         "txn_per_month": "Transactions / month", "avg_txn": "Avg. transaction value"}
order = list(names)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.9), gridspec_kw={"width_ratios": [1.3, 1], "wspace": 0.3})
yy = np.arange(len(order))
for j, (mid, lo, hi, lab, col) in enumerate([("raw_diff", "raw_lo", "raw_hi", "As joined", BLUE),
                                              ("within_diff", "within_lo", "within_hi", "Within the matching cell", ORANGE)]):
    sd = np.array([b18[f].std() for f in order])
    m, l, h = (ft.loc[order, c].values / sd for c in (mid, lo, hi))
    off = 0.15 if j == 0 else -0.15
    a1.errorbar(m, yy + off, xerr=[m - l, h - m], fmt="o", color=col, ms=7, lw=2.2, capsize=0, mec="white", mew=1, label=lab)
a1.axvline(0, color=INK2, lw=1)
a1.set_yticks(yy, [names[f] for f in order])
a1.set(title="Churner minus non-churner gap (100 random twin draws)", xlabel="Gap in standard deviations (dot = mean, bar = 95% band)")
value_grid(a1, "x")
a1.legend(loc="upper left", fontsize=8.5)
labs = ["Bank:\njoin keys only", "Bank: keys +\njoined behaviour", "BankChurners:\ndemographics", "BankChurners:\nreal behaviour"]
cols = [BLUE, BLUE, GREY, GREEN]
a2.bar(range(4), auc.auc, 0.62, color=cols, zorder=2)
for i, v in enumerate(auc.auc):
    a2.text(i, v + 0.012, f"{v:.2f}", ha="center", fontsize=11, fontweight="bold", color=INK)
a2.axhline(0.5, color=INK2, ls=(0, (4, 3)), lw=1)
a2.set_xticks(range(4), labs, fontsize=8)
a2.set(title="How well each data source predicts churn", ylabel="Prediction score, AUC (0.5 = coin flip, 1 = perfect)", ylim=(0.4, 1.0))
value_grid(a2)
header(fig, "The synthetic join carries no behavioural signal, but real behaviour carries a lot",
       "Gaps between churners and stayers disappear once age, gender and income are held equal, and adding them does not improve prediction")
caption(fig, "Matched card behaviour only seems to differ for churners because it copies their age, gender and income, while real "
             "card behaviour in BankChurners spots churners far better than demographics, which do no better than a coin flip.")
save(fig, "07_join_validation.png")

# ===================== 08 Segments =====================
seg = pd.read_csv(P + "segments_profile.csv").sort_values("churn_rate")
risk_c = {"Critical": ORANGE, "High": ORANGE, "Moderate": BLUE, "Low": GREEN}
cols = [risk_c[r] for r in seg.risk_level]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.6), sharey=True, gridspec_kw={"wspace": 0.06})
y = np.arange(len(seg))
names = [s.split(" ", 1)[1].replace(" (", "\n(") for s in seg.segment]
a1.barh(y, seg.churn_rate * 100, 0.62, color=cols, zorder=2)
a1.axvline(OVERALL * 100, color=INK2, ls=(0, (4, 3)), lw=1)
a1.text(OVERALL * 100 + 1, 3.42, f"bank avg {OVERALL:.0%}", fontsize=8, color=INK2)
for yi, v, r, n, sh in zip(y, seg.churn_rate, seg.risk_level, seg.customers, seg.share_of_base):
    a1.text(v * 100 + 1.5, yi, f"{v:.0%}  ·  {r}", va="center", fontsize=9, color=INK, fontweight="bold")
a1.set_yticks(y, [f"{nm}\n{n:,} customers ({sh:.0%})" for nm, n, sh in zip(names, seg.customers, seg.share_of_base)], fontsize=8.6)
a1.set(title="Churn rate", xlabel="Churn rate", xlim=(0, 118))
pct_axis(a1, "x"); value_grid(a1, "x")
a2.barh(y, seg.realised_loss_eur / 1000, 0.62, color=cols, zorder=2)
for yi, v, sh in zip(y, seg.realised_loss_eur, seg.share_of_churn):
    a2.text(v / 1000 + 6, yi, f"EUR {v / 1000:.0f}k  ({sh:.0%} of churners)", va="center", fontsize=9, color=INK)
a2.set(title="Estimated annual revenue lost to churn (EUR 350 per customer)", xlabel="EUR thousands", xlim=(0, 520))
value_grid(a2, "x")
header(fig, "Highest churn rate and largest revenue leak are different segments",
       f"Four rule-based segments; estimated revenue lost to churn EUR {seg.realised_loss_eur.sum() / 1000:.0f}k a year")
caption(fig, "The two small critical segments (11% of customers) lose EUR 287k a year, but single-product customers are the "
             "largest leak at EUR 335k, so churn rate alone would point retention spend at the wrong place.")
save(fig, "08_segments.png")

# ===================== 09 Telco benchmark =====================
d = pd.read_csv(P + "telco_features.csv")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.7), gridspec_kw={"wspace": 0.22})
tb = d.groupby("tenure_years").Churn.mean()
bt = bank.assign(ty=bank.Tenure.clip(upper=5)).groupby("ty").Exited.mean()
for s, c, lab in [(tb, ORANGE, "Telco"), (bt, BLUE, "Bank")]:
    a1.plot(s.index, s * 100, color=c, lw=2.4, marker="o", ms=6, mec="white", mew=1.2)
    a1.text(5.15, s.iloc[-1] * 100, lab, va="center", fontsize=9.5, color=c, fontweight="bold")
a1.set(title="Churn by tenure", xlabel="Years with provider (5 = 5 or more)", ylabel="Churn rate", ylim=(0, 60), xlim=(-0.2, 5.8))
pct_axis(a1); value_grid(a1)
sv = d.groupby("n_services").Churn.mean()
bp = bank.groupby("NumOfProducts").Exited.mean()
a2.plot(sv.index, sv * 100, color=ORANGE, lw=2.4, marker="o", ms=6, mec="white", mew=1.2)
a2.plot(bp.index, bp * 100, color=BLUE, lw=2.4, marker="o", ms=6, mec="white", mew=1.2)
a2.text(9.15, sv.iloc[-1] * 100, "Telco\n(services)", va="center", fontsize=9, color=ORANGE, fontweight="bold")
a2.text(4.2, bp.iloc[-1] * 100, "Bank (products)", va="center", fontsize=9, color=BLUE, fontweight="bold")
a2.set(title="Churn by number of products / services held", xlabel="Number held", ylabel="Churn rate",
       ylim=(0, 108), xticks=range(1, 10), xlim=(0.7, 10.2))
pct_axis(a2); value_grid(a2)
header(fig, "The bank breaks both telco churn rules: tenure doesn't protect, and bundles don't retain",
       "Telco (7,043 customers, 26.5% churn) vs bank (10,000 customers, 20.4% churn)")
caption(fig, "Telco churn falls steadily with tenure and, beyond three services, with bundle depth, while bank churn is flat over "
             "tenure and explodes at 3+ products, which suggests those bundles were sold rather than chosen.")
save(fig, "09_telco_benchmark.png")

# ===================== 10 Driver odds ratios =====================
orr = pd.read_csv(P + "drivers_odds_ratios.csv")
orr = orr.sort_values("odds_ratio")
fig, ax = plt.subplots(figsize=(10, 6))
y = np.arange(len(orr))
cols = [GREY if not s else (ORANGE if o > 1 else GREEN) for s, o in zip(orr.significant, orr.odds_ratio)]
ax.hlines(y, orr.ci_lo, orr.ci_hi, color=cols, lw=2.6)
ax.scatter(orr.odds_ratio, y, s=60, color=cols, zorder=3, edgecolor="white", lw=1)
ax.axvline(1, color=INK2, lw=1)
ax.set_xscale("log")
ax.set_xticks([0.25, 0.5, 1, 2, 4, 10, 30, 100], ["0.25", "0.5", "1", "2", "4", "10", "30", "100"])
ax.set_yticks(y, orr.feature)
for yi, (_, r) in zip(y, orr.iterrows()):
    fm = ".3f" if 0.9 < r.odds_ratio < 1.1 else ".2f"  # show 3 decimals near 1 so a significant CI never prints as 1.00
    ax.text(160, yi, f"{r.odds_ratio:{fm}}  [{r.ci_lo:{fm}}-{r.ci_hi:{fm}}]", va="center", fontsize=8.3,
            color=INK if r.significant else INK2)
ax.set(xlabel="How much each factor multiplies the odds of churning (odds ratio, log scale; 1 = no effect)", xlim=(0.25, 150))
value_grid(ax, "x")
ax.text(0.27, len(orr) - 0.3, "lowers churn", fontsize=8.5, color=GREEN, fontweight="bold")
ax.text(1.1, len(orr) - 0.3, "raises churn", fontsize=8.5, color=ORANGE, fontweight="bold")
header(fig, "Holding everything else fixed, products, inactivity, age and Germany still drive churn",
       "Each factor's effect with all the others held equal (logistic regression, 10,000 customers); bars = 95% range; grey = no clear effect", top=0.86)
caption(fig, "With everything else held equal, one product still multiplies the odds of leaving by 4.7, inactivity by 2 (and by 2.6 "
             "more after 46) and Germany by 2.7, while zero balance, card ownership and salary make no clear difference.")
save(fig, "10_driver_odds_ratios.png")
