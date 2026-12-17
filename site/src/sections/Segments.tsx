import { data, type Segment } from "../lib/data";
import { eur, int, pct } from "../lib/format";
import { Badge, ChartFrame, DataTable, Section } from "../components/ui";
import { RateBars, RateTable } from "../components/charts";

const RULES: Record<Segment["id"], string> = {
  S1: "Holds 3 or 4 products",
  S2: "Aged 46+ and inactive, with 1–2 products",
  S3: "One product, not already in S2",
  S4: "Two products, not already in S2",
};
const ACTION: Record<Segment["id"], string> = {
  S1: "Stop pushing extra products; review what these customers actually use.",
  S2: "Spot the slowdown early and have a person call.",
  S3: "Help them find a genuinely useful second product.",
  S4: "Protect: no aggressive third-product selling.",
};

export function Segments() {
  const segs = data.segments;
  const rates = segs.map((s) => ({ label: s.id, n: s.customers, churned: s.churned, rate: s.churnRate, ci: s.churnCI }));
  return (
    <Section id="segments" eyebrow="D · Segmentation" title="Four segments, each with its own reason to leave and its own fix"
      lede={<p>Customers are assigned by simple, auditable rules, applied in order so every customer is in exactly one segment. A shallow decision tree, fitted as a check, splits on the same three variables (age, then activity and product count). The rules were kept because they are stable, can be written in SQL, and a product team can act on each one.</p>}>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {segs.map((s) => (
          <article key={s.id} className="flex flex-col rounded-xl border border-line bg-white p-5">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-ink-3">{s.id}</span>
              <Badge tone={s.risk === "Critical" ? "risk" : s.risk === "Low" ? "good" : "warn"}>{s.risk} risk</Badge>
            </div>
            <h3 className="mt-2 text-base font-semibold leading-snug text-ink">{s.name}</h3>
            <p className="mt-1 text-[0.8rem] text-ink-3">{RULES[s.id]}</p>
            <dl className="tabular mt-4 grid grid-cols-2 gap-x-3 gap-y-3 text-sm">
              <div><dt className="text-[0.75rem] text-ink-3">Customers</dt><dd className="font-semibold text-ink">{int(s.customers)} <span className="font-normal text-ink-3">({pct(s.share, 0)})</span></dd></div>
              <div><dt className="text-[0.75rem] text-ink-3">Churn</dt><dd className="font-semibold text-ink">{pct(s.churnRate)}</dd></div>
              <div><dt className="text-[0.75rem] text-ink-3">Revenue lost</dt><dd className="font-semibold text-ink">{eur(s.lostRevenue)}</dd></div>
              <div><dt className="text-[0.75rem] text-ink-3">At risk next year</dt><dd className="font-semibold text-ink">{eur(s.atRiskRevenue)}</dd></div>
              <div><dt className="text-[0.75rem] text-ink-3">Avg age</dt><dd className="text-ink-2">{s.age.toFixed(0)}</dd></div>
              <div><dt className="text-[0.75rem] text-ink-3">Active</dt><dd className="text-ink-2">{pct(s.active, 0)}</dd></div>
              <div><dt className="text-[0.75rem] text-ink-3">In Germany</dt><dd className="text-ink-2">{pct(s.germany, 0)}</dd></div>
              <div><dt className="text-[0.75rem] text-ink-3">Zero balance</dt><dd className="text-ink-2">{pct(s.zeroBalance, 0)}</dd></div>
            </dl>
            <p className="mt-4 border-t border-line pt-3 text-sm leading-snug text-ink-2"><span className="font-semibold text-ink">Play: </span>{ACTION[s.id]}</p>
          </article>
        ))}
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1.1fr_1fr]">
        <ChartFrame title="Churn rate by segment" sub="Bars show the observed rate; hover for the 95% interval."
          chart={<RateBars data={rates} reference={data.kpis.churnRate} refLabel="Bank average" labelFor={(v) => ({ S1: "Over-sold", S2: "Dormant", S3: "1 product", S4: "2 products" } as Record<string, string>)[v]} yMax={1} />}
          table={<RateTable data={rates} labelFor={(v) => segs.find((s) => s.id === v)!.name} groupHead="Segment" />} />
        <ChartFrame title="Where the money is: observed loss vs next-year exposure"
          sub="Over-sold customers had the highest churn rate, but few of them remain. Single-product customers carry most of next year's risk."
          chart={
            <div className="space-y-4 pt-1">
              {segs.map((s) => {
                const max = Math.max(...segs.map((x) => x.lostRevenue));
                return (
                  <div key={s.id}>
                    <p className="text-[0.82rem] font-medium text-ink-2">{s.name}</p>
                    <div className="mt-1 grid grid-cols-[1fr_auto] items-center gap-x-2 gap-y-1">
                      <div className="h-3 rounded-r bg-muted" style={{ width: `${(s.lostRevenue / max) * 100}%` }} title={`Observed loss ${eur(s.lostRevenue)}`} />
                      <span className="tabular w-14 text-right text-xs text-ink-3">{eur(s.lostRevenue)}</span>
                      <div className="h-3 rounded-r bg-risk" style={{ width: `${(s.atRiskRevenue / max) * 100}%` }} title={`At risk next year ${eur(s.atRiskRevenue)}`} />
                      <span className="tabular w-14 text-right text-xs font-semibold text-ink">{eur(s.atRiskRevenue)}</span>
                    </div>
                  </div>
                );
              })}
              <div className="flex gap-4 text-xs text-ink-3">
                <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[3px] bg-muted" />Observed loss (churned × €{data.meta.revenuePerCustomer})</span>
                <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[3px] bg-risk" />At risk next year (remaining × churn rate × €{data.meta.revenuePerCustomer})</span>
              </div>
            </div>
          }
          table={<DataTable head={["Segment", "Observed loss", "At risk next year", "Share of churners"]} align={["l", "r", "r", "r"]}
            rows={segs.map((s) => [s.name, eur(s.lostRevenue), eur(s.atRiskRevenue), pct(s.shareOfChurn)])} />}
          footer="'At risk next year' assumes each segment's historical churn rate repeats for the customers still there. It is a planning estimate, not a forecast." />
      </div>
    </Section>
  );
}
