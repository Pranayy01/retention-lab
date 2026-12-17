# The Retention Lab

**Why do bank customers leave, and which product changes could keep them?**

**▶ Live dashboard: [pranayy01.github.io/retention-lab](https://pranayy01.github.io/retention-lab/)** · [Full report (PDF)](report/retention_lab_report.pdf)

A product analytics case study of churn at a European retail bank, run on public datasets. It covers the full path from messy raw data to tested product bets: a data-quality audit, behavioural analysis, segmentation, a SQL risk score, a check of every key finding against a second independent bank, a designed A/B test, and an interactive dashboard where every number is calculated by the pipeline.

![The Retention Lab dashboard](docs/screenshots/dashboard.png)

> **About the data.** The main dataset is a widely used public teaching dataset and is probably synthetic or heavily anonymised. It describes no real bank, and this project is not affiliated with or endorsed by any bank or company. Patterns are associations; only the proposed experiment can show cause.

---

## The problem

One customer in five (20.4%, 2,037 of 10,000) closed their account. The bank only finds out once they have gone: it has no early warning and no clear view of which customers are leaving or why.

## Business questions

1. Who churns, and which behaviours go with it once other factors are held constant?
2. Which customer segments carry the most risk and the most revenue at stake?
3. Do the patterns hold up in independent data, or are they quirks of one dataset?
4. Which product changes are worth testing first, and how would we know they worked?
5. What should the bank measure so it can act *before* a customer leaves?

## Key findings

| # | Finding | Evidence | Confidence |
|---|---|---|---|
| 1 | **Single-product customers churn 3.7× as often as two-product customers** (27.7% vs 7.6%) | Holds within every age band and country; odds ratio 4.7 after adjustment | High: also seen at a second bank (25.6% with one relationship) |
| 2 | **The single-product segment is 45% of the base but 47% of churners**, and carries €264k of the €425k at risk next year | Segment analysis | High |
| 3 | **Inactive customers aged 46+ (with one or two products) churn at 67%** | Inactivity × age interaction, likelihood-ratio p = 0.004 | Medium: the inactivity signal replicates; the activity flag's definition is undocumented |
| 4 | **Customers with 3+ products churn at 86%** (326 customers) | Odds ratio 79 | **Low**: the cliff does *not* appear at the second bank, where 3+ relationships churn *less* |
| 5 | **German customers churn twice as often as French** (32.4% vs 16.2%) | Holds at equal product count | Medium: Germany has no zero balances at all, so part of the gap may be how data was recorded |
| 6 | **Tenure has no relationship with churn** (χ² p = 0.18), unlike telecoms, where churn falls steeply with tenure | Cross-industry benchmark | High |
| 7 | **Falling activity is the strongest early-warning signal** at the second bank: 42.1% churn in the fifth whose activity fell most vs 7.1% in the fifth that held up best | Real per-customer behaviour (BankChurners) | High for direction, not for exact size at this bank |
| 8 | **Look-alike card data adds nothing.** Joining simulated card spending by gender × age × income leaves model AUC unchanged (0.721 → 0.719) | 100 matching draws, within-cell tests | High: so it drives no decision |

Revenue figures use an **assumed** €350 per customer per year: observed loss €713k (2,037 × €350), and €425k at risk next year if each segment's churn rate repeats.

## Recommendations

Ranked with ICE (impact × confidence × ease). The scores are analyst judgement, and the reasoning for each is shown in the dashboard.

1. **Offer single-product customers one well-matched second product**, A/B tested first. Fee-free, with a suitability check and a hard stop at two products.
2. **Start recording per-customer activity** (*Engagement Momentum*: last 30 days vs the customer's own usual level), so the bank can act before customers leave.
3. **Stop proactive third-product selling** and review customers who already hold 3+. Low cost, but lower confidence because the finding doesn't replicate.
4. **Relationship-manager call when a customer aged 46+ goes quiet**, using the activity score from step 2.
5. Longer term: a **"make us your main account"** journey (salary in, bills out).

## Experiment design

| | |
|---|---|
| Hypothesis | A guided second-product offer lowers 12-month churn among single-product customers (two-sided test) |
| Eligible | 3,547 single-product customers still with the bank, excluding the dormant 46+ segment |
| Primary metric | 12-month churn · *secondary:* 90-day take-up, Engagement Momentum · *guardrails:* moves to 3+ products, complaints, early cancellations, opt-outs |
| Sample size | **6,136 per arm** to detect a 2-point fall from 20.4% (α = 0.05, power 0.80) |
| Honest constraint | This dataset supports about 1,773 per arm, enough to detect ≈3.7 points, not 2. The dashboard's calculator shows the trade-off. |
| Decision rule | Ship only if churn falls significantly, no guardrail is breached, and the offer costs under ≈€7 per customer (the value of a 2-point fall) |

## The interactive dashboard

| | |
|---|---|
| ![Explorer](docs/screenshots/explorer.png) | ![Experiment lab](docs/screenshots/experiment.png) |
| **Behaviour explorer**: filter by products, activity, age, country, gender, balance and card; every rate is recomputed with a 95% interval | **Experimentation lab**: test design plus a live sample-size calculator |
| ![Revenue](docs/screenshots/revenue.png) | ![Cross-checks](docs/screenshots/evidence.png) |
| **Revenue scenarios**: observed vs at-risk vs hypothetically recoverable, with a sensitivity table | **Cross-checks**: which findings replicate at a second bank, and which don't |

Sections: overview · executive dashboard · behaviour explorer · segmentation · revenue opportunity · product strategy (ICE) · experimentation lab · cross-checks · methodology and data quality. Every chart has a table view, and the layout works from 390 px phones to wide desktops.

## Methodology

- **Data quality first.** 28 issues logged with *found → action → why*. One changed the results: in the raw Excel, the credit-card column was an exact copy of the activity column. It was restored from the vendor's clean copy and reconciled with 0 mismatches on 110,000 values.
- **Drivers.** Univariate churn rates with Wilson 95% intervals, then a logistic regression with 500 bootstrap resamples for the odds-ratio intervals (cross-validated AUC 0.839 vs 0.841 in-sample, so not over-fitted).
- **Segmentation.** Four rule-based, mutually exclusive segments. The rules were chosen over k-means because they are stable, can be written in SQL, and each maps to one action; a shallow decision tree picked the same splits.
- **SQL.** Four business queries, including a transparent points-based risk score with calibrated tiers (AUC 0.83 on a 30% holdout vs 0.85 for a logistic regression on the same inputs). Every query is run on SQLite **and** DuckDB, with identical results.
- **Cross-dataset validation.** The datasets share no customers and no keys, so they are **compared, never merged** for conclusions. A look-alike join was tested explicitly and set aside because it adds no information.
- **Fraud is not churn.** Fraud is excluded from spending measures and never used as a proxy for churn.

Full detail (data dictionary, join method, every assumption): [docs/methodology.md](docs/methodology.md). Full written report: [report/retention_lab_report.pdf](report/retention_lab_report.pdf).

## Limitations

- The main dataset is probably synthetic, and its patterns are cleaner than real banking data.
- It is a single snapshot with no dates, so it shows association, not cause or sequence.
- The 3+ product finding does not replicate in independent data.
- Revenue per customer (€350) is an assumption, not a measurement.
- The early-warning metrics need data the bank does not yet collect. They are proposals, not results.

## Tech stack

| Layer | Tools |
|---|---|
| Analysis | Python 3.11 · pandas · NumPy · SciPy · scikit-learn · matplotlib |
| SQL | Standard SQL with CTEs and window functions, run on SQLite and DuckDB |
| Report | HTML → PDF via headless Edge/Chrome · Jupyter walkthrough notebook |
| Dashboard | React 19 · TypeScript · Vite · Tailwind CSS 4 · Recharts |

## Repository structure

```
retention-lab/
├── src/                      # pipeline, run in numeric order
│   ├── 01_clean_bank.py        # audit and clean the main bank data
│   ├── 02_profile_bank.py      # profiling statistics
│   ├── 03_run_sql.py           # run sql/queries.sql on SQLite + DuckDB, validate the risk score
│   ├── 04_clean_b_c.py         # audit and clean card-transaction and telecom data
│   ├── 05_transactions.py      # spending categories, cardholder cohorts, fraud
│   ├── 06_join.py              # look-alike join test + second-bank cross-check
│   ├── 07_segments_benchmark.py
│   ├── 08_drivers_model.py     # odds ratios with bootstrap intervals
│   ├── 09_charts.py            # static report charts
│   ├── 10_build_report.py      # HTML report
│   ├── 11_build_notebook.py    # walkthrough notebook
│   └── 12_export_site_data.py  # writes every number the dashboard shows
├── sql/queries.sql           # the four business queries, commented
├── report/                   # written report (HTML + PDF)
├── notebooks/                # executed walkthrough notebook
├── charts/                   # static PNG charts used in the report
├── data/
│   ├── raw/                  # you download the datasets here (not committed)
│   └── processed/            # aggregate outputs; row-level files are regenerated
├── site/                     # the interactive dashboard (React + Vite)
│   ├── src/data/site-data.json   # generated by 12_export_site_data.py
│   └── scripts/check-stats.mjs   # tests the dashboard's statistics against the pipeline
└── docs/                     # methodology and screenshots
```

## Run it yourself

**Dashboard only** (no data download needed; `site-data.json` is committed):

```bash
cd site
npm install
npm run dev        # http://localhost:5173
npm test           # checks the calculator and data against pipeline values
npm run build      # static site in site/dist
```

**Full pipeline:**

1. Download the four datasets listed below into `data/raw/`.
2. Install the Python packages and run the scripts in order:

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
for f in src/[01][0-9]_*.py; do python "$f"; done     # a few minutes; card transactions are the slow step
jupyter nbconvert --to notebook --execute --inplace notebooks/walkthrough.ipynb
# optional PDF: any Chromium browser, e.g.
# msedge --headless --no-pdf-header-footer --print-to-pdf=report/retention_lab_report.pdf report/retention_lab_report.html
```

## Deploy

The dashboard is a static site, and `vite.config.ts` uses a relative base, so it works from any path.

- **GitHub Pages:** the included workflow (`.github/workflows/deploy.yml`) builds `site/` and publishes it on every push to `main`. In the repository settings, enable *Pages → Source: GitHub Actions*.
- **Netlify / Vercel:** base directory `site`, build command `npm run build`, publish directory `dist`.

## Data sources

| Role | Dataset | Notes |
|---|---|---|
| Main bank | *Bank Customer Churn*: 10,000 customers in France, Germany and Spain, as a messy two-sheet Excel file plus a clean copy | Public teaching dataset, a version of the Kaggle "Churn Modelling" data |
| Second bank (validation) | [Credit Card Customers (BankChurners)](https://www.kaggle.com/datasets/sakshigoyal7/credit-card-customers) | 10,127 US card customers with real per-customer activity |
| Card transactions | [Credit Card Transactions Dataset](https://www.kaggle.com/datasets/priyamchoksi/credit-card-transactions-dataset) | Simulated US transactions, 1.3 million rows |
| Telecom benchmark | [Telco Customer Churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn) | IBM sample data, 7,043 customers |

Raw data is **not** redistributed here. Each dataset keeps its original licence and terms; check them before any reuse.

## AI disclosure

AI assistance (Anthropic's Claude) was used to write and debug code, build the dashboard, and draft parts of the text. The analytical decisions were made, reviewed and are owned by the author: which methods to use, how to read the results, what to recommend, and what *not* to claim. Every number in the report and dashboard is produced by the code in this repository, not written by hand.
