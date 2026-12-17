import { useState } from "react";
import { data } from "../lib/data";
import { int, pct } from "../lib/format";
import { Card, ChartFrame, DataTable, Note, Section, Segmented } from "../components/ui";
import { C } from "../components/charts";

function Forest() {
  const rows = data.odds;
  const lo = 0.3, hi = 120;
  const x = (v: number) => ((Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo))) * 100;
  const ticks = [0.5, 1, 2, 5, 10, 50, 100];
  return (
    <div>
      <div className="space-y-1.5">
        {rows.map((r) => {
          const color = !r.significant ? C.muted : r.or > 1 ? C.risk : C.good;
          return (
            <div key={r.feature} className="group grid grid-cols-[minmax(110px,150px)_1fr_64px] items-center gap-3 text-[0.82rem]" title={`${r.feature}: odds ratio ${r.or.toFixed(2)} (95% CI ${r.lo.toFixed(2)}–${r.hi.toFixed(2)})`}>
              <span className="truncate text-ink-2">{r.feature}</span>
              <div className="relative h-5">
                <div className="absolute inset-y-0 border-l border-dashed border-ink-3/60" style={{ left: `${x(1)}%` }} />
                <div className="absolute top-1/2 h-[2px] -translate-y-1/2 rounded" style={{ left: `${x(Math.max(lo, r.lo))}%`, width: `${x(Math.min(hi, r.hi)) - x(Math.max(lo, r.lo))}%`, background: color }} />
                <div className="absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-white" style={{ left: `${x(r.or)}%`, background: color }} />
              </div>
              <span className="tabular text-right font-semibold text-ink">{r.or >= 10 ? r.or.toFixed(0) : r.or.toFixed(2)}×</span>
            </div>
          );
        })}
      </div>
      <div className="relative ml-[calc(min(150px,30%)+0.75rem)] mr-[calc(64px+0.75rem)] mt-2 h-4 text-[0.7rem] text-ink-3">
        {ticks.map((t) => <span key={t} className="tabular absolute -translate-x-1/2" style={{ left: `${x(t)}%` }}>{t}</span>)}
      </div>
      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-3">
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-risk" />Higher odds of churn</span>
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-good" />Lower odds of churn</span>
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-muted" />Interval includes 1 (no clear link)</span>
      </div>
    </div>
  );
}

const JOIN_LABEL: Record<string, string> = {
  "join keys (A)": "Main bank: gender, age band, income only",
  "join keys + joined B behaviour (A)": "Main bank: the same, plus matched card spending",
  "demographics (BankChurners)": "Second bank: demographics only (no better than chance)",
  "real transaction behaviour (BankChurners)": "Second bank: real transaction behaviour",
};

export function Methodology() {
  const [ds, setDs] = useState<"A" | "B" | "C">("A");
  const audit = data.audit.filter((r) => r.dataset.startsWith(ds));
  const v = data.sql.q4Validation, m = data.model;
  return (
    <Section id="methodology" eyebrow="H · Methodology & data quality" title="How the numbers were made, and how far to trust them"
      lede={<p>Everything is reproducible from the repository: Python for cleaning and modelling, SQL for the core business questions, and one export script that writes every number on this page.</p>}>
      <div className="grid gap-5 lg:grid-cols-[1.25fr_1fr]">
        <ChartFrame title="What goes with churn when everything else is held equal"
          sub="Odds ratios from a logistic regression with 500 bootstrap resamples (95% intervals). Log scale. Reference groups: 2 products, age 31–45, France, male, active."
          chart={<Forest />}
          table={<DataTable head={["Factor", "Odds ratio", "95% CI", "Clear link?"]} align={["l", "r", "r", "l"]}
            rows={data.odds.map((r) => [r.feature, r.or.toFixed(2), `${r.lo.toFixed(2)} – ${r.hi.toFixed(2)}`, r.significant ? "Yes" : "No"])} />}
          footer={`Cross-validated AUC ${m.auc_cv5.toFixed(3)} (5-fold) vs ${m.auc_in_sample.toFixed(3)} in-sample, so the model is not over-fitted. Inactivity × age 46+ interaction: likelihood-ratio test p = ${m.q3_interaction_p.toFixed(4)}. Odds ratios describe association, not cause.`} />

        <div className="space-y-5">
          <Card title="SQL risk score: is it calibrated?" sub="A transparent points-based score written in SQL. Each tier should churn more than the one below, and it does.">
            <DataTable head={["Tier", "Score", "Customers", "Actual churn"]} align={["l", "l", "r", "r"]}
              rows={data.sql.q4Calibration.map((r) => [r.tier, r.score_band, int(r.customers), pct(r.churn_rate)])} />
            <p className="mt-3 text-xs leading-relaxed text-ink-3">AUC {v.auc_in_sample.toFixed(2)} in-sample, {v.auc_score_holdout.toFixed(2)} on a 30% holdout; a logistic regression on the same inputs reaches {v.auc_logit_same_features_holdout.toFixed(2)}. The simple score gives up little accuracy for full transparency.</p>
          </Card>
          <Card title="Look-alike join: tested, then set aside" sub="Can card behaviour from another dataset add anything? Matched on gender × age band × income fifth, 100 random draws.">
            <DataTable head={["Model (5-fold cross-validated)", "AUC"]} align={["l", "r"]} rows={data.join.auc.map((r) => [JOIN_LABEL[r.model] ?? r.model, r.auc.toFixed(3)])} />
            <p className="mt-3 text-xs leading-relaxed text-ink-3">{pct(data.join.coverage, 2)} of customers matched on all three keys. Matched spending adds nothing beyond the keys themselves; real behaviour (second bank) predicts churn far better than demographics. Matched data is therefore description only.</p>
          </Card>
        </div>
      </div>

      <div className="mt-5">
        <Card title="Data-quality log" sub="Every issue found, what was done and why. Nothing was silently dropped.">
          <div className="mb-4">
            <Segmented label="Dataset" value={ds} onChange={setDs} options={[{ value: "A", label: "Main bank" }, { value: "B", label: "Card transactions" }, { value: "C", label: "Telecom" }]} />
          </div>
          <div className="max-h-[440px] overflow-auto">
            <DataTable head={["Column", "Issue", "Found", "Action", "Why"]} rows={audit.map((r) => [<span className="font-medium text-ink">{r.column.replace(/,(?=\S)/g, ", ")}</span>, r.issue, r.found, r.action, r.why])} />
          </div>
        </Card>
      </div>

      <div className="mt-5 grid gap-5 md:grid-cols-2">
        <Card title="Limitations to keep in mind">
          <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink-2">
            <li>The main dataset is a public teaching dataset and is probably synthetic or heavily anonymised. Its patterns are cleaner than real banking data.</li>
            <li>It is one snapshot with no dates, so it cannot show what happened <i>before</i> a customer left. Associations here are not causes.</li>
            <li>The over-selling cliff (3+ products) does not replicate at a second bank. Treat it as specific to this data until confirmed.</li>
            <li>Germany has no zero-balance accounts at all, a sign that part of the country gap may come from how data was recorded.</li>
            <li>Revenue uses an assumed €{data.meta.revenuePerCustomer} per customer per year. Real value varies widely by customer.</li>
            <li>The early-warning metrics need data the bank does not yet collect, so they are proposals, not results.</li>
          </ul>
        </Card>
        <Card title="Data sources">
          <ul className="space-y-3 text-sm leading-relaxed text-ink-2">
            <li><b className="text-ink">Main bank.</b> "Bank Customer Churn": 10,000 customers in France, Germany and Spain, two linked sheets. A widely used public teaching dataset (a version of the Kaggle "Churn Modelling" data).</li>
            <li><b className="text-ink">Second bank.</b> "Credit Card Customers" (BankChurners), Kaggle: {int(data.bankchurners.customers)} US credit-card customers.</li>
            <li><b className="text-ink">Card transactions.</b> "Credit Card Transactions Dataset", Kaggle: simulated US transactions.</li>
            <li><b className="text-ink">Telecom.</b> "Telco Customer Churn", IBM sample data via Kaggle.</li>
          </ul>
          <p className="mt-3 text-xs text-ink-3">Raw data is not redistributed in the repository. Check each source's licence before reuse.</p>
        </Card>
      </div>
      <div className="mt-5"><Note title="Reproduce it">Clone the repository, download the four datasets into <code className="rounded bg-white px-1">data/raw/</code>, and run the pipeline scripts in order. The README has the exact commands.</Note></div>
    </Section>
  );
}
