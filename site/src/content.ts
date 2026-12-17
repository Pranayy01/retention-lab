// Written content and analyst judgements. Numbers that come from data are NOT typed here:
// they are read from site-data.json where they are displayed. The ICE scores below are
// judgement calls (1-5); the rationale for each is shown on the page.

export type Intervention = {
  id: string; title: string; segment: string; problem: string; solution: string; behaviour: string;
  success: string; guardrail: string; complexity: "Low" | "Medium" | "High";
  impact: number; confidence: number; ease: number;
  why: { impact: string; confidence: string; ease: string };
  kind: "Intervention" | "Foundation";
};

export const interventions: Intervention[] = [
  {
    id: "second-product", kind: "Intervention",
    title: "Guided second product for single-product customers",
    segment: "S3",
    problem: "One account with nothing attached is easy to walk away from. Single-product customers are the bank's largest source of lost revenue.",
    solution: "One personalised, fee-free offer of a product the customer does not already hold (by default a savings pot with round-ups), after a suitability and consent check.",
    behaviour: "A second, used product: money or bills that would have to be moved before the customer could leave.",
    success: "12-month churn (A/B test); second-product take-up within 90 days",
    guardrail: "Moves to 3+ products, complaints, cancellations within 90 days",
    complexity: "Medium", impact: 5, confidence: 3, ease: 4,
    why: {
      impact: "Largest pool: the most customers at risk next year and the largest observed loss.",
      confidence: "The gap holds in every age group and country, survives adjustment, and repeats at a second bank. Direction of cause is still unproven.",
      ease: "Uses existing products and channels; needs an eligibility rule and offer logic.",
    },
  },
  {
    id: "instrument", kind: "Foundation",
    title: "Start recording per-customer activity (Engagement Momentum)",
    segment: "All",
    problem: "The bank only learns a customer was unhappy once they have left. It has no usage history to warn it earlier.",
    solution: "A daily per-customer transaction count and a weekly score comparing the last 30 days with the customer's own usual level.",
    behaviour: "Not a customer change: it lets the bank act while there is still time.",
    success: "Share of churners flagged at least 30 days before they leave",
    guardrail: "False-alert rate; outreach volume per relationship manager",
    complexity: "High", impact: 4, confidence: 4, ease: 2,
    why: {
      impact: "Every early-warning idea depends on it, including the 46+ outreach below.",
      confidence: "At the second bank, falling activity is the strongest churn signal in the data.",
      ease: "Needs data-engineering work: a warehouse table and a scoring job.",
    },
  },
  {
    id: "third-product", kind: "Intervention",
    title: "Guardrail on third-product sales, and a review for those who have one",
    segment: "S1",
    problem: "Almost everyone with three or more products left. The products look sold rather than chosen.",
    solution: "No proactive third-product offers; customers who already hold 3+ get a review that consolidates them to what they use.",
    behaviour: "Fewer unwanted products; fewer customers who feel over-sold.",
    success: "6-month churn of customers with 3+ products",
    guardrail: "Revenue per customer; complaints about removed products",
    complexity: "Low", impact: 2, confidence: 2, ease: 5,
    why: {
      impact: "Very few such customers are left, so the money at stake next year is small.",
      confidence: "The cliff at 3+ does not appear at the second bank, where customers with 3+ relationships churn less, not more. It may be specific to this dataset.",
      ease: "A sales-rule change plus a short review script.",
    },
  },
  {
    id: "dormant", kind: "Intervention",
    title: "Relationship-manager call when a customer aged 46+ goes quiet",
    segment: "S2",
    problem: "Inactive customers aged 46+ leave at a very high rate, and no one notices until they have gone.",
    solution: "Within 30 days of an inactivity alert, a call with a life-stage offer (retirement savings, wealth review).",
    behaviour: "Re-engagement: the customer starts using the account again.",
    success: "6-month churn of alerted customers vs a held-out group",
    guardrail: "Contact opt-outs; complaint rate",
    complexity: "Medium", impact: 3, confidence: 3, ease: 2,
    why: {
      impact: "Very high churn, but only a few hundred such customers remain.",
      confidence: "Strong association, and inactivity rises before churn at the second bank; but how this bank sets its 'active' flag is undocumented.",
      ease: "Depends on the activity score above and on relationship-manager capacity.",
    },
  },
  {
    id: "main-account", kind: "Intervention",
    title: "'Make us your main account' journey",
    segment: "All",
    problem: "The bank does not know whether it is a customer's main bank, and a secondary account is easy to close.",
    solution: "A guided switch for salary and direct debits, plus a Primary-Account flag to track it.",
    behaviour: "Salary paid in and bills going out: the account becomes part of daily life.",
    success: "Primary-Account Share; churn of switched vs not-switched customers",
    guardrail: "Switch failures; customer-service contacts",
    complexity: "High", impact: 4, confidence: 2, ease: 2,
    why: {
      impact: "Potentially large, because it touches every customer.",
      confidence: "Evidence is indirect: in telco, autopay customers churn far less. The bank data has no payment field to test it.",
      ease: "Needs payment-switching support and new data on incoming payments.",
    },
  },
];

export const ice = (i: Intervention) => i.impact * i.confidence * i.ease;

export const metrics = [
  {
    name: "Engagement Momentum",
    warns: "disengagement",
    formula: "Transactions in the last 30 days ÷ (transactions in days 31–120 ÷ 3). Alert when below the threshold for two weeks running. Customers with fewer than 3 transactions in days 31–120 are flagged 'low activity' instead (no division by zero). Weekly.",
    why: "Activity falls before people leave: at the second bank, customers whose activity fell most churned far more often.",
    build: "Daily per-customer transaction counts in the warehouse; a weekly scoring job.",
  },
  {
    name: "Product Fit Ratio",
    warns: "over-selling",
    formula: "Share of customers with exactly 2 active products, plus the number who moved to 3+ products in the last 90 days. Monthly.",
    why: "Products can be seen while the customer is still here, and product count is the clearest churn signal in this data.",
    build: "Open and close dates per product (today only a count exists) and the channel that sold it.",
  },
  {
    name: "Primary-Account Share",
    warns: "switching",
    formula: "Share of customers whose salary is paid in, or who have 2+ active direct debits. Monthly.",
    why: "Switching banks starts with moving salary and bills; in telco, customers on automatic payment churn at less than half the rate of those who pay manually.",
    build: "Detection of recurring payers (such as employers) and direct-debit events.",
  },
];
