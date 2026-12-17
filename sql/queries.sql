/* =====================================================================
   The Retention Lab - core business questions in SQL
   ---------------------------------------------------------------------
   Tables:
     bank_customers   - Dataset A, after cleaning (src/01_clean_bank.py):
                        one row per CustomerId, Geography standardised,
                        Balance/EstimatedSalary numeric EUR, flags 0/1,
                        HasCrCard restored (the raw file had it overwritten
                        by IsActiveMember; see report section 1.1).
     cc_transactions  - Dataset B (not used in these queries)
     telco_customers  - Dataset C (not used in these queries)

   Dialect: standard SQL with CTEs and window functions. The one
   non-ANSI keyword is LIMIT in Query 4 (ANSI: FETCH FIRST 200 ROWS ONLY);
   it works on SQLite, PostgreSQL, DuckDB and MySQL. Checked by
   src/03_run_sql.py on SQLite 3.42 and DuckDB: identical results on both.
   Integer division is avoided with explicit * 1.0.
   ===================================================================== */


/* ---------------------------------------------------------------------
   QUERY 1 - Multi-dimensional churn rate
   Geography x Gender x Age band, segments with >= 50 customers only,
   ordered by churn rate descending.
   Assumptions:
     - Age bands: 18-30, 31-45, 46-60, 60+ (inclusive edges, so
       '60+' means Age > 60, i.e. 61 and over: no overlap at 60).
     - Minimum age in data is 18, so no "under 18" bucket is needed;
       any out-of-range age would surface as 'Unknown' rather than vanish.
   --------------------------------------------------------------------- */
WITH banded AS (
    SELECT
        Geography,
        Gender,
        CASE
            WHEN Age BETWEEN 18 AND 30 THEN '18-30'
            WHEN Age BETWEEN 31 AND 45 THEN '31-45'
            WHEN Age BETWEEN 46 AND 60 THEN '46-60'
            WHEN Age > 60              THEN '60+'
            ELSE 'Unknown'
        END                                   AS age_band,
        Exited
    FROM bank_customers
)
SELECT
    Geography,
    Gender,
    age_band,
    COUNT(*)                                  AS customers,
    SUM(Exited)                               AS churned,
    ROUND(AVG(Exited * 1.0), 4)               AS churn_rate
FROM banded
GROUP BY Geography, Gender, age_band
HAVING COUNT(*) >= 50                         -- suppress unstable small cells
ORDER BY churn_rate DESC, customers DESC;


/* ---------------------------------------------------------------------
   QUERY 2 - Balance cohort analysis
   Cohorts: Zero, Low (0 < bal < 50k), Mid (50k <= bal < 150k), High (150k+).
   Assumptions:
     - The "1-50k" band is read as any positive balance below 50,000
       (balances are continuous; a 0.50 EUR balance is still Low, not Zero).
     - Boundaries are half-open [lower, upper) so every customer lands in
       exactly one cohort.
     - churn_rate_vs_bank = cohort churn / overall bank churn
       (1.00 = average, 1.20 = 20% more likely to churn than average).
   --------------------------------------------------------------------- */
WITH cohorts AS (
    SELECT
        CASE
            WHEN Balance = 0       THEN '1. Zero Balance'
            WHEN Balance < 50000   THEN '2. Low (1-50k)'
            WHEN Balance < 150000  THEN '3. Mid (50k-150k)'
            ELSE                        '4. High (150k+)'
        END                AS balance_cohort,
        Exited,
        CreditScore,
        NumOfProducts
    FROM bank_customers
),
overall AS (
    SELECT AVG(Exited * 1.0) AS bank_churn_rate
    FROM bank_customers
),
cohort_stats AS (
    SELECT
        balance_cohort,
        COUNT(*)                       AS total_customers,
        SUM(Exited)                    AS churned_customers,
        AVG(Exited * 1.0)              AS churn_rate,
        AVG(CreditScore * 1.0)         AS avg_credit_score,
        AVG(NumOfProducts * 1.0)       AS avg_num_products
    FROM cohorts
    GROUP BY balance_cohort
)
SELECT
    cs.balance_cohort,
    cs.total_customers,
    cs.churned_customers,
    ROUND(cs.churn_rate, 4)                         AS churn_rate,
    ROUND(cs.avg_credit_score, 1)                   AS avg_credit_score,
    ROUND(cs.avg_num_products, 2)                   AS avg_num_products,
    ROUND(cs.churn_rate / o.bank_churn_rate, 2)     AS churn_rate_vs_bank
FROM cohort_stats AS cs
CROSS JOIN overall AS o                             -- single-row CTE, safe cross join
ORDER BY cs.balance_cohort;


/* ---------------------------------------------------------------------
   QUERY 3 - Product penetration vs churn: is HasCrCard a retention
   signal, or is it confounded by IsActiveMember?
   Output: 2x2 grid (card x active) with churn per cell, plus the
   within-row card effect so the reader does not have to subtract.
   --------------------------------------------------------------------- */
WITH cell AS (
    SELECT
        IsActiveMember,
        HasCrCard,
        COUNT(*)              AS customers,
        AVG(Exited * 1.0)     AS churn_rate
    FROM bank_customers
    GROUP BY IsActiveMember, HasCrCard
)
SELECT
    CASE IsActiveMember WHEN 1 THEN 'Active' ELSE 'Inactive' END           AS activity,
    MAX(CASE WHEN HasCrCard = 0 THEN customers END)                        AS n_no_card,
    MAX(CASE WHEN HasCrCard = 1 THEN customers END)                        AS n_card,
    ROUND(MAX(CASE WHEN HasCrCard = 0 THEN churn_rate END), 4)             AS churn_no_card,
    ROUND(MAX(CASE WHEN HasCrCard = 1 THEN churn_rate END), 4)             AS churn_card,
    ROUND(MAX(CASE WHEN HasCrCard = 1 THEN churn_rate END)
        - MAX(CASE WHEN HasCrCard = 0 THEN churn_rate END), 4)             AS card_effect_pp
FROM cell
GROUP BY IsActiveMember
ORDER BY IsActiveMember DESC;

/* INTERPRETATION (results from the cleaned data):

                     No card    Card     Card effect
     Active          16.4%      13.4%    -3.0 pp   (chi-sq p = 0.005)
     Inactive        25.7%      27.3%    +1.6 pp   (p = 0.26, not significant)
     Overall         20.8%      20.2%    -0.6 pp   (p = 0.49, not significant)

   1. On its own, holding a credit card is not a retention signal:
      20.8% vs 20.2% is noise.
   2. It is not classic confounding either: card holders are no more
      likely to be active (51% vs 52%), so activity is not hiding a card
      effect. It is effect modification: the card goes with 3 pp lower
      churn only for customers who are already active, and makes no
      difference for inactive ones. A likelihood-ratio test of the
      card x activity interaction confirms the two rows differ
      (p = 0.004; src/08_drivers_model.py).
   3. Activity matters far more: active customers churn 12-14 pp less
      in both columns, about 4x any card effect.
   Product implication: card ownership ("penetration") is the wrong KPI.
   A card the customer does not use does not keep them; card use does.
   NOTE: the raw messy file had HasCrCard overwritten with IsActiveMember.
   On that file this query returns only the diagonal cells (100%
   overlap); this exact question is how the corruption was caught. */


/* ---------------------------------------------------------------------
   QUERY 4 - Compound churn-risk score (pure SQL)
   score = SUM(weight_i * normalised_feature_i), range 0..1

   Feature normalisation (each mapped to 0..1, 1 = riskiest):
     f_age       Age risk is not linear (section 1.2: churn peaks at 46-60, then
                 falls), so map by band: 18-30 -> 0.0, 31-45 -> 0.3,
                 46-60 -> 1.0, 60+ -> 0.5
     f_products  U-shaped: 2 products -> 0.0 (8% churn), 1 -> 0.4 (28%),
                 3+ -> 1.0 (83-100%)
     f_inactive  1 - IsActiveMember
     f_germany   1 if Germany (32% churn vs 16-17% elsewhere)
     f_female    1 if Female (25% vs 16%)
     f_credit    min-max scaled low credit score: (850 - score) / (850 - 350)

   Weights, set roughly in proportion to each feature's churn-rate lift in
   section 1 (high-risk level minus low-risk level) and checked against the
   decision tree, which split on Age first, then Products, then Activity:
     age 0.30 (44 pp lift) | products 0.25 (75 pp lift, but only 3% are 3+) |
     inactive 0.20 (13 pp) | germany 0.15 (16 pp) | female 0.05 (9 pp) |
     credit 0.05 (weak except < 383)                        Sum = 1.00
   Validation (src/03_run_sql.py): AUC = 0.815 in-sample (the weights were
   set from churn rates on these same 10,000 customers); on a stratified 30%
   holdout the fixed-weight score scores 0.83, and a logistic regression on the
   same six features fitted on the other 70% scores 0.85, so the hand weights
   are not overfit. Top score decile churned 72% vs 2% in the bottom decile.

   Tiers: mutually exclusive score bands, calibrated on the historical churn
   of all 10,000 customers in each band, so each tier label carries a
   real historical churn rate:
     Critical  >= 0.75      n = 277   -> 92% churned
     High      0.65-0.75    n = 277   -> 73% churned
     Medium    0.60-0.65    n = 461   -> 60% churned
     Low       < 0.60       n = 8,985 -> 15% churned
   The top-200 list's lowest score is about 0.62, so it holds only Critical,
   High and Medium customers; Low exists so every score has a defined tier.
   ("Top 3 contributing features" = the 3 largest weight * feature terms.)
   --------------------------------------------------------------------- */
WITH features AS (
    SELECT
        CustomerId,
        Exited,
        Age,
        NumOfProducts,
        IsActiveMember,
        Geography,
        Gender,
        CreditScore,
        CASE
            WHEN Age <= 30 THEN 0.0
            WHEN Age <= 45 THEN 0.3
            WHEN Age <= 60 THEN 1.0
            ELSE 0.5
        END                                                AS f_age,
        CASE
            WHEN NumOfProducts >= 3 THEN 1.0
            WHEN NumOfProducts = 1  THEN 0.4
            ELSE 0.0
        END                                                AS f_products,
        1.0 - IsActiveMember                               AS f_inactive,
        CASE WHEN Geography = 'Germany' THEN 1.0 ELSE 0.0 END AS f_germany,
        CASE WHEN Gender = 'Female'     THEN 1.0 ELSE 0.0 END AS f_female,
        (850.0 - CreditScore) / (850.0 - 350.0)            AS f_credit
    FROM bank_customers
),
contributions AS (
    -- weighted terms kept separately so we can rank them per customer
    SELECT
        CustomerId,
        Exited,
        Age, NumOfProducts, IsActiveMember, Geography, Gender, CreditScore,
        0.30 * f_age       AS c_age,
        0.25 * f_products  AS c_products,
        0.20 * f_inactive  AS c_inactive,
        0.15 * f_germany   AS c_germany,
        0.05 * f_female    AS c_female,
        0.05 * f_credit    AS c_credit
    FROM features
),
scored AS (
    SELECT
        CustomerId, Exited,
        Age, NumOfProducts, IsActiveMember, Geography, Gender, CreditScore,
        c_age, c_products, c_inactive, c_germany, c_female, c_credit,
        c_age + c_products + c_inactive + c_germany + c_female + c_credit AS risk_score
    FROM contributions
),
top200 AS (
    -- rank only customers still with the bank; CustomerId breaks ties
    SELECT
        CustomerId, risk_score,
        Age, NumOfProducts, IsActiveMember, Geography, Gender, CreditScore,
        c_age, c_products, c_inactive, c_germany, c_female, c_credit
    FROM scored
    WHERE Exited = 0
    ORDER BY risk_score DESC, CustomerId
    LIMIT 200
),
long_form AS (
    -- unpivot: one row per customer x feature, with a readable raw value
    SELECT CustomerId, 'Age'          AS feature, CAST(Age AS VARCHAR(20))            AS raw_value, c_age      AS contribution FROM top200
    UNION ALL
    SELECT CustomerId, 'NumOfProducts', CAST(NumOfProducts AS VARCHAR(20)),                             c_products FROM top200
    UNION ALL
    SELECT CustomerId, 'Inactive',      CASE IsActiveMember WHEN 0 THEN 'Yes' ELSE 'No' END,            c_inactive FROM top200
    UNION ALL
    SELECT CustomerId, 'Geography',     Geography,                                                       c_germany  FROM top200
    UNION ALL
    SELECT CustomerId, 'Gender',        Gender,                                                          c_female   FROM top200
    UNION ALL
    SELECT CustomerId, 'CreditScore',   CAST(CreditScore AS VARCHAR(20)),                               c_credit   FROM top200
),
ranked_drivers AS (
    SELECT
        CustomerId,
        feature || ' = ' || raw_value AS driver,
        ROW_NUMBER() OVER (PARTITION BY CustomerId
                           ORDER BY contribution DESC, feature) AS driver_rank
    FROM long_form
    WHERE contribution > 0                      -- a zero term is not a "driver"
)
SELECT
    t.CustomerId,
    ROUND(t.risk_score, 3)                                            AS risk_score,
    CASE
        WHEN t.risk_score >= 0.75 THEN 'Critical'
        WHEN t.risk_score >= 0.65 THEN 'High'
        WHEN t.risk_score >= 0.60 THEN 'Medium'
        ELSE 'Low'
    END                                                               AS risk_tier,
    MAX(CASE WHEN d.driver_rank = 1 THEN d.driver END)                AS top_driver_1,
    MAX(CASE WHEN d.driver_rank = 2 THEN d.driver END)                AS top_driver_2,
    MAX(CASE WHEN d.driver_rank = 3 THEN d.driver END)                AS top_driver_3
FROM top200 AS t
LEFT JOIN ranked_drivers AS d
       ON d.CustomerId = t.CustomerId
      AND d.driver_rank <= 3
GROUP BY t.CustomerId, t.risk_score
ORDER BY t.risk_score DESC, t.CustomerId;
