// Typed access to site-data.json, produced by src/12_export_site_data.py.
// Nothing on the site is typed in by hand: every figure comes from this file.
import raw from "../data/site-data.json";

export type Rate = { label: string; n: number; churned: number; rate: number; ci: [number, number] };

export type Segment = {
  id: "S1" | "S2" | "S3" | "S4"; name: string; customers: number; share: number; churned: number; retained: number;
  churnRate: number; churnCI: [number, number]; risk: string; age: number; female: number; germany: number; tenure: number;
  balance: number; zeroBalance: number; products: number; active: number; card: number;
  lostRevenue: number; atRiskRevenue: number; shareOfChurn: number;
};

export type OddsRow = { feature: string; or: number; lo: number; hi: number; significant: boolean };

export type AuditRow = { dataset: string; column: string; issue: string; found: string; action: string; why: string };

export type DimName = "geography" | "gender" | "age" | "products" | "active" | "balance" | "tenure" | "card" | "segment";

type SiteData = {
  meta: { revenuePerCustomer: number };
  kpis: { customers: number; churned: number; churnRate: number; lostRevenue: number; atRiskRevenue: number; activeShare: number };
  dims: Record<DimName, string[]>;
  cube: number[][];
  segments: Segment[];
  odds: OddsRow[];
  model: { auc_in_sample: number; auc_cv5: number; q3_interaction_p: number };
  profile: { ageMedian: Record<string, number>; tenureChi2P: number; tenureSpearman: number; zeroBalanceShare: number;
             zeroBalanceGermany: number; zeroByProducts: Record<string, Record<string, number>> };
  sql: {
    q1: { Geography: string; Gender: string; age_band: string; customers: number; churned: number; churn_rate: number }[];
    q2: { balance_cohort: string; total_customers: number; churned_customers: number; churn_rate: number;
          avg_credit_score: number; avg_num_products: number; churn_rate_vs_bank: number }[];
    q3: { activity: string; n_no_card: number; n_card: number; churn_no_card: number; churn_card: number; card_effect_pp: number }[];
    q4Top: { CustomerId: number; risk_score: number; risk_tier: string; top_driver_1: string; top_driver_2: string; top_driver_3: string }[];
    q4Tiers: Record<string, number>;
    q4Calibration: { tier: string; score_band: string; customers: number; churn_rate: number }[];
    q4Validation: { auc_in_sample: number; auc_score_holdout: number; auc_logit_same_features_holdout: number; top200_min_score: number };
  };
  audit: AuditRow[];
  transactions: {
    categories: { category: string; spend_share: number; txn_share: number; rank_spend: number; rank_freq: number; median_amt: number }[];
    cohorts: { cohort: string; cardholders: number; txn_per_month: number; median_txn: number; annual_spend: number; age: number; online_share: number; any_fraud: number }[];
    fraud: { transactions: number; fraudTransactions: number; fraudRate: number; genuineCardholders: number; cardholdersWithFraud: number };
  };
  join: { auc: { model: string; auc: number }[]; coverage: number;
          features: { feature: string; raw_diff: number; raw_lo: number; raw_hi: number; within_diff: number; within_lo: number; within_hi: number; share_sig: number }[];
          representativeness: { variable: string; enriched_mean: string | number; all_mean: string | number; std_mean_diff: string | number }[] };
  telco: { customers: number; churnRate: number; byTenure: Rate[]; byServices: Rate[]; byContract: Rate[]; byPayment: Rate[] };
  bankchurners: { customers: number; churnRate: number; byRelationships: Rate[]; byInactiveMonths: Rate[]; byActivityChange: Rate[];
                  medianTxnChurned: number; medianTxnRetained: number; medianChangeChurned: number; medianChangeRetained: number; emThreshold: number };
  experiment: { baseline: number; mde: number; alpha: number; power: number; nPerArm: number; eligible: number; segmentChurn: number;
                singleProductChurn: number; newSingleProductPerYear: number; eligibleWithCard: number; eligibleZeroBalance: number };
};

export const data = raw as unknown as SiteData;

export const DIM_ORDER: DimName[] = ["geography", "gender", "age", "products", "active", "balance", "tenure", "card", "segment"];

export const segById = (id: Segment["id"]) => data.segments.find((s) => s.id === id)!;
