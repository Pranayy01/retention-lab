# Methodology, data dictionary and assumptions

The detail behind [the README](../README.md). Every number referred to here is produced by the scripts in `src/`.

## Pipeline and built-in checks

| Step | Script | Check |
|---|---|---|
| Clean the main bank data | `01_clean_bank.py` | The cleaned file is reconciled against the vendor's clean copy: 0 mismatches on 110,000 values |
| Profile | `02_profile_bank.py` | Wilson intervals; chi-square and Spearman tests for tenure |
| SQL | `03_run_sql.py` | Every query runs on SQLite **and** DuckDB with identical results; the risk score is re-implemented in pandas and asserted equal to the SQL output |
| Card and telecom data | `04_clean_b_c.py`, `05_transactions.py` | Duplicates, sentinels and fraud-only cards are logged, not silently dropped |
| Look-alike join | `06_join.py` | 100 random draws; gaps reported with 95% bands and re-tested within matching cells |
| Segments and benchmark | `07_segments_benchmark.py` | Segments are mutually exclusive and sum to 10,000 |
| Drivers | `08_drivers_model.py` | 500 bootstrap resamples; 5-fold cross-validated AUC; likelihood-ratio test for the interaction |
| Report and notebook | `09`–`11` | Executive-summary length asserted at build time |
| Dashboard data | `12_export_site_data.py` | Asserts totals (10,000 customers, 2,037 churned), segment revenue, and the 6,136 sample size; `site/scripts/check-stats.mjs` re-checks the dashboard's maths |

## Data sources

| Role | File | Rows | Notes |
|---|---|---|---|
| Main bank | `Bank_Churn_Messy.xlsx` (sheets Customer_Info, Account_Info) + `Bank_Churn.csv` (clean copy) | 10,000 after cleaning | A public teaching dataset. The clean copy is used **only** to recover corrupted or placeholder values and to reconcile the result. |
| Card transactions | `credit_card_transactions.csv` | 1,296,675 transactions, 983 cards | Simulated US data in **USD** |
| Telecom benchmark | `WA_Fn-UseC_-Telco-Customer-Churn.csv` | 7,043 | IBM sample data |
| Second bank (validation) | `BankChurners.csv` | 10,127 | The only data with real card behaviour and churn for the same customer. Used solely to test what the other datasets cannot. |

## Data dictionary: derived fields

| Field | Table | Definition |
|---|---|---|
| `has_zero_balance` | bank_clean | Balance = 0.00 |
| `is_outlier_<col>` | bank_clean | Outside the IQR 1.5× fences (flagged, never removed) |
| `pure_fraud_card` | b_txn | Card whose transactions are 100% fraud (75 cards). Not customers; excluded from features. |
| `txn_per_month` | b_cardholders | Legitimate transactions ÷ months between first and last transaction |
| `avg_txn`, `median_txn` | b_cardholders | Mean / median transaction amount (USD) |
| `annual_spend` | b_cardholders | Total spend ÷ months active × 12 (USD) |
| `merchant_diversity` | b_cardholders | Shannon entropy over the 14 categories ÷ ln(14), on a 0–1 scale |
| `online_share` | b_cardholders | Share of transactions in shopping_net, misc_net or grocery_net |
| `fraud_exposure` | b_cardholders | Fraud transactions ÷ all transactions; `any_fraud` = at least one |
| `cohort` | b_cardholders | Frequency × ticket size, cut at 72 transactions/month and USD 44 (natural gaps) |
| `cell` | join | Gender \| age band \| income quintile (main bank: salary; cards: annual spend) |
| `segment` | bank_segments | S1 3+ products → S2 age 46+ and inactive → S3 one product → S4 otherwise (two products), assigned in that order |

## The look-alike join, and why it was set aside

- **Key:** gender × age band × income quintile. Country is unusable because the card data is US-only. Income is compared as a *rank* (salary quintile vs spend quintile), so EUR and USD are never mixed. The assumption is that spend rank tracks income rank.
- **Method:** each bank customer gets a random "behavioural twin" from genuine adult cardholders in the same cell, drawn with replacement. If a cell is empty, matching falls back to gender × age. The draw is repeated 100 times.
- **Coverage:** 99.56% matched on the full key; the 0.44% that fall back are all in one cell with no cardholders. Every standardised mean difference between matched and all customers is ≤ 0.012.
- **Result:** churner vs non-churner gaps in joined features come entirely from the keys. Within a cell every gap is about zero, and adding joined features moves the churn model's AUC from 0.721 to 0.719. At the second bank, where behaviour and churn belong to the same person, demographics alone give AUC 0.50 and real behaviour 0.89.
- **Decision:** joined features are description only and drive no conclusion.

## Key analytical decisions

- **Look-alike join with 100 draws plus a second-bank cross-check**, instead of deterministic cell averages. It shows how much results move between draws, and tests what the join can tell us instead of assuming it.
- **Rule-based segmentation instead of k-means.** A depth-2 tree ranks age > activity > products. The features are mostly binary, with a spike of zero balances, so k-means would split on balance and country. Rules are stable, can be written in SQL, and each segment maps to one intervention.
- **The A/B test targets single-product customers**, the largest revenue pool, and tests whether the one-vs-two-product gap is causal. The three-product guardrail also guards against mis-selling.
- **The product-holding pattern is the headline** because it is the largest effect, holds within every age band and country, and its one-product half replicates at a second bank.

## Assumptions

- Age bands 18–30 / 31–45 / 46–60 / 61+, with inclusive edges.
- The "low balance" band means 0 < balance < 50,000; all ranges are half-open.
- Revenue: €350 per retained customer per year (an illustrative planning figure). Observed loss = churned × 350. At risk next year = remaining customers × segment churn rate × 350.
- Risk-score weights follow each feature's churn lift (full rationale in the SQL comments). Tiers are score bands (Critical ≥ 0.75, High 0.65–0.75, Medium 0.60–0.65, Low < 0.60), each labelled with its historical churn rate.
- Sample size: two-proportion z-test without continuity correction, two-sided α = 0.05, power 0.80, p1 = 0.204, p2 = 0.184 → **6,136 per arm** (Fleiss, Levin & Paik, 2003). Sensitivity: a 21.25% baseline (the segment's own rate) needs 6,337 per arm; 27.7% needs 7,680.
- Only the 3,547 single-product customers still with the bank can be offered anything. At about 1,773 per arm, this dataset can detect a 3.7-point drop, not 2. Reaching 12,272 customers assumes this data is a sample of a larger bank.
- Break-even: a 2-point fall among those 3,547 keeps about 71 customers (≈ €24.8k a year), so the offer must cost under ≈ €7 per customer reached.
- 70% of eligible customers already hold a credit card, so the default offer is a savings product. Household-level randomisation would apply only if the bank had household IDs; this data has none.
- The Engagement Momentum alert threshold (0.545) is the 20th percentile of the second bank's Q4/Q1 activity ratio. It is a starting point, to be recalibrated on the bank's own data.
