import { data } from "../lib/data";
import { int, pct } from "../lib/format";
import { Badge, ChartFrame, DataTable, Note, Section } from "../components/ui";
import { RateBars, RateTable } from "../components/charts";

const B = data.bankchurners, T = data.telco, X = data.transactions;

export function Evidence() {
  const rel = B.byRelationships;
  return (
    <Section id="evidence" eyebrow="Cross-checks" title="Does the story hold up somewhere else?"
      lede={<p>A pattern seen in one dataset could just be a quirk of that dataset. So each main finding was checked against a second, independent bank: {int(B.customers)} US credit-card customers with real per-customer activity history. The two banks were <b>compared, never merged</b>: they share no customers and no IDs.</p>}>
      <div className="mb-6 overflow-x-auto rounded-xl border border-line bg-white p-5">
        <DataTable head={["Finding in the main bank", "At the second bank", "Verdict"]}
          rows={[
            ["One product churns much more than two", `1 relationship: ${pct(rel[0].rate)}; 4 to 6: ${pct(Math.min(...rel.slice(3).map((r) => r.rate)))} to ${pct(Math.max(...rel.slice(3).map((r) => r.rate)))}`, <Badge tone="good">Replicates</Badge>],
            ["3+ products: almost everyone leaves", `No cliff: 3 relationships churn ${pct(rel[2].rate)}, below average`, <Badge tone="risk">Does not replicate</Badge>],
            ["Inactive customers churn more", `1 month inactive: ${pct(B.byInactiveMonths[0].rate)}; 4 months: ${pct(B.byInactiveMonths[3].rate)}`, <Badge tone="good">Replicates</Badge>],
            ["Country and gender effects", "No country field; US-only data", <Badge tone="warn">Not testable</Badge>],
          ]} />
        <p className="mt-3 text-xs leading-relaxed text-ink-3">So the over-selling finding gets lower confidence in section F. It may be real for this bank, or an artefact of a dataset that is probably synthetic.</p>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <ChartFrame title="Second bank: churn by number of relationships"
          sub="One and two relationships churn most; from three on, churn falls. No cliff at three."
          chart={<RateBars data={rel} reference={B.churnRate} refLabel="Second-bank average" labelFor={(v) => `${v}`} />}
          table={<RateTable data={rel} groupHead="Relationships" />}
          footer="Relationship count = number of products held with the bank (Total_Relationship_Count)." />
        <ChartFrame title="Second bank: falling activity is the clearest warning sign"
          sub={`Customers grouped into fifths by how much their transaction count changed between Q1 and Q4.`}
          chart={<RateBars data={B.byActivityChange} reference={B.churnRate} refLabel="Second-bank average" labelFor={(v) => (v === "Fell most" ? "Fell most" : v === "Held up best" ? "Held up" : `Q${v}`)} />}
          table={<RateTable data={B.byActivityChange} groupHead="Activity change (fifth)" />}
          footer={`Median transactions in the year: ${B.medianTxnChurned} for churned vs ${B.medianTxnRetained} for retained customers. This is the evidence behind the Engagement Momentum metric; its starting alert threshold (${B.emThreshold}) is the 20th percentile of this ratio and should be recalibrated on the bank's own data.`} />
      </div>

      <h3 className="mt-14 text-lg font-semibold text-ink">Context from two other industries</h3>
      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <ChartFrame title="Telecom: automatic payment goes with far lower churn"
          sub={`${int(T.customers)} telecom customers (IBM sample data). The idea behind the Primary-Account Share metric.`}
          chart={<RateBars data={T.byPayment} reference={T.churnRate} refLabel="Telco average" labelFor={(v) => v.replace(" (automatic)", " (auto)").replace("Electronic check", "E-check").replace("Mailed check", "Mailed").replace("Bank transfer", "Bank")} />}
          table={<RateTable data={T.byPayment} groupHead="Payment method" />}
          footer="Different industry, different customers: used only to suggest an idea to test, never as evidence about the bank." />
        <ChartFrame title="Telecom: churn falls steeply with tenure"
          sub="In telecom, tenure matters a lot. In the main bank it does not matter at all, which says bank churn is driven by something other than time."
          chart={<RateBars data={T.byTenure} reference={T.churnRate} refLabel="Telco average" labelFor={(v) => (v === "5" ? "5+ yrs" : `${v} yr`)} />}
          table={<RateTable data={T.byTenure} labelFor={(v) => (v === "5" ? "5+" : v)} groupHead="Tenure (years)" />}
          footer={`Main bank: tenure vs churn, chi-square p = ${data.profile.tenureChi2P.toFixed(2)} across 11 tenure years.`} />
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1.2fr_1fr]">
        <ChartFrame title="Card spending: what everyday banking looks like"
          sub={`${int(X.fraud.transactions)} simulated card transactions. Share of spend vs share of transactions by category (top 8 by spend).`}
          chart={
            <div className="space-y-2.5">
              {X.categories.slice(0, 8).map((c) => (
                <div key={c.category} className="grid grid-cols-[120px_1fr] items-center gap-3 text-sm">
                  <span className="truncate text-ink-2">{c.category.replace(/_/g, " ")}</span>
                  <div className="space-y-1">
                    <div className="flex items-center gap-2"><div className="h-2.5 rounded-r bg-data" style={{ width: `${c.spend_share * 400}%` }} /><span className="tabular text-xs text-ink-2">{pct(c.spend_share, 0)}</span></div>
                    <div className="flex items-center gap-2"><div className="h-2.5 rounded-r bg-muted" style={{ width: `${c.txn_share * 400}%` }} /><span className="tabular text-xs text-ink-3">{pct(c.txn_share, 0)}</span></div>
                  </div>
                </div>
              ))}
              <div className="flex gap-4 pt-1 text-xs text-ink-3">
                <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[3px] bg-data" />Share of spend</span>
                <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[3px] bg-muted" />Share of transactions</span>
              </div>
            </div>
          }
          table={<DataTable head={["Category", "Spend share", "Transaction share", "Median amount ($)"]} align={["l", "r", "r", "r"]}
            rows={X.categories.map((c) => [c.category.replace(/_/g, " "), pct(c.spend_share), pct(c.txn_share), c.median_amt.toFixed(2)])} />} />
        <div className="space-y-4">
          <Note tone="caution" title="Fraud is not churn">
            {pct(X.fraud.fraudRate, 2)} of transactions are flagged as fraud, and {pct(X.fraud.cardholdersWithFraud, 0)} of cardholders were hit at least once.
            The data has no churn field, so it says nothing about whether fraud victims leave. Fraud was excluded from spending measures and never used as a stand-in for churn.
          </Note>
          <Note title="Why the card data was not joined to the bank">
            The two datasets share no customer ID. A look-alike match on gender, age and income was tested (section H): matched spending added nothing
            beyond those three fields (AUC {data.join.auc[0].auc.toFixed(3)} → {data.join.auc[1].auc.toFixed(3)}). So it is shown as description only and drives no decision.
          </Note>
        </div>
      </div>
    </Section>
  );
}
