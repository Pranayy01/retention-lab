"""Build and execute notebooks/walkthrough.ipynb - a guided tour of the pipeline outputs.
The notebook re-runs nothing heavy: it reads data/processed and charts/ produced by scripts 01-10."""
import nbformat as nbf
from nbformat.v4 import new_notebook, new_markdown_cell as md, new_code_cell as code

cells = [
    md("# The Retention Lab: pipeline walkthrough\n"
       "A short tour of the outputs behind the report. The analysis itself is in `src/01_*.py` to `src/10_*.py` "
       "(run in numeric order from the project root). Every table here is read from `data/processed/`, so it matches the report."),
    code("import os, json, pandas as pd\nfrom IPython.display import Image, display\n"
         "os.chdir('..') if os.path.basename(os.getcwd()) == 'notebooks' else None\n"
         "pd.set_option('display.max_colwidth', 120); P = 'data/processed/'\n"
         "show = lambda f, w=900: display(Image(filename=f'charts/{f}', width=w))"),
    md("## 1.1 Data quality audit\nFound -> did -> why, for every issue across the three datasets. "
       "The one that changes results most: in the raw Excel the card column is a copy of the activity column."),
    code("audit = pd.concat([pd.read_csv(P+'audit_bank.csv'), pd.read_csv(P+'audit_b_c.csv')])\n"
         "audit[['dataset','column','issue','found','action']]"),
    code("# the corrupted column, shown directly on the raw file\n"
         "raw = pd.read_excel('data/raw/Bank_Churn_Messy.xlsx', 'Account_Info')\n"
         "print('HasCrCard == IsActiveMember on', f\"{(raw.HasCrCard == raw.IsActiveMember).mean():.0%}\", 'of raw rows')"),
    md("## 1.2 Profile of the bank (Dataset A)\nTwo products is the sweet spot; tenure makes no difference; activity does."),
    code("st = json.load(open(P+'profile_stats.json'))\n"
         "print('churn rate', round(st['churn_rate'],4)); print('tenure chi-square p', round(st['tenure']['chi2_independence_p'],3))\n"
         "pd.DataFrame(st['products']['by_count']).T"),
    code("for f in ['01_age_geo_churn.png','02_balance_zero_inflation.png','03_tenure_paradox.png','04_products_churn.png']: show(f)"),
    md("## 1.3 Transactions (Dataset B)\nSpend and frequency have different leading categories; fraud is too rare to stand in for churn."),
    code("display(pd.read_csv(P+'b_categories.csv').sort_values('rank_spend').head(6)); display(pd.read_csv(P+'b_cohorts.csv'))\n"
         "show('05_category_volume_vs_frequency.png'); show('06_cardholder_cohorts.png')"),
    md("## 1.4 The synthetic join and its validation\nThe matched behaviour adds nothing beyond the age, gender and income used to match; "
       "real behaviour in BankChurners predicts churn well."),
    code("display(pd.read_csv(P+'join_feature_tests.csv')); display(pd.read_csv(P+'join_auc.csv')); show('07_join_validation.png')"),
    md("## 2. Segments and telco benchmark\nSingle-product customers are the largest pool of lost revenue; the 3+ segment has the highest churn."),
    code("pd.read_csv(P+'segments_profile.csv')[['segment','customers','churn_rate','realised_loss_eur','forward_risk_eur','risk_level']]"),
    code("show('08_segments.png'); show('09_telco_benchmark.png')\nprint(open(P+'benchmark_tables.txt').read()[:1500])"),
    md("## 3. SQL results (queries in `sql/queries.sql`)"),
    code("for i in range(1,5): print(f'Query {i}'); display(pd.read_csv(P+f'sql_q{i}.csv').head(8))"),
    md("Q4 tiers are mutually exclusive score bands calibrated on all 10,000 customers; the AUC is checked on a stratified 30% holdout."),
    code("display(pd.read_csv(P+'sql_q4_calibration.csv')); print(json.load(open(P+'sql_q4_validation.json')))"),
    md("## 4. Adjusted drivers behind the root causes"),
    code("display(pd.read_csv(P+'drivers_odds_ratios.csv')); show('10_driver_odds_ratios.png')\n"
         "print(json.load(open(P+'drivers_model_stats.json')))  # in-sample vs 5-fold AUC, Q3 interaction test"),
    md("## 4.3 Sample size check"),
    code("from scipy.stats import norm\nimport math\np1, p2 = 0.204, 0.184; za, zb = norm.ppf(0.975), norm.ppf(0.80); pb = (p1+p2)/2\n"
         "n = (za*math.sqrt(2*pb*(1-pb)) + zb*math.sqrt(p1*(1-p1)+p2*(1-p2)))**2 / (p1-p2)**2\n"
         "print(f'n per arm = {n:.1f} -> {math.ceil(n):,}; total {2*math.ceil(n):,}')"),
    md("Sensitivity to the baseline, and how many single-product customers are actually still customers (only they can be offered anything)."),
    code("def n_arm(p1, d=0.02):\n    p2 = p1 - d; pb = (p1 + p2) / 2\n"
         "    return math.ceil((za*math.sqrt(2*pb*(1-pb)) + zb*math.sqrt(p1*(1-p1)+p2*(1-p2)))**2 / d**2)\n"
         "seg = pd.read_csv(P+'bank_segments.csv').merge(pd.read_csv(P+'bank_clean.csv'), on='CustomerId')\n"
         "s3 = seg[seg.segment.str.startswith('S3')]\n"
         "for name, p in [('bank-wide', 0.204), ('S3 segment', s3.Exited.mean()), ('all single-product', 0.277)]:\n"
         "    print(f'baseline {p:.2%} ({name}): {n_arm(p):,} per arm')\n"
         "print('S3 customers', len(s3), '| still customers', (s3.Exited == 0).sum(), '| already hold a card', f'{s3[s3.Exited == 0].HasCrCard.mean():.0%}')"),
]
nb = new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
nbf.write(nb, "notebooks/walkthrough.ipynb")
print("notebook written")
