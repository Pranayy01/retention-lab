import { useState } from "react";
import { data, type Segment } from "../lib/data";
import { eur, int, pct } from "../lib/format";
import { Card, DataTable, Note, Section, Segmented, Slider } from "../components/ui";

export function Revenue() {
  const [segId, setSegId] = useState<Segment["id"]>("S3");
  const [reach, setReach] = useState(0.5);
  const [cut, setCut] = useState(0.02);
  const [arpu, setArpu] = useState(data.meta.revenuePerCustomer);
  const seg = data.segments.find((s) => s.id === segId)!;
  const R = data.meta.revenuePerCustomer;

  const observed = seg.churned * arpu;
  const atRisk = seg.retained * seg.churnRate * arpu;
  const effectiveCut = Math.min(cut, seg.churnRate);
  const kept = seg.retained * reach * effectiveCut;
  const recoverable = kept * arpu;
  const maxBar = Math.max(observed, atRisk, 1);

  const reachSteps = [0.25, 0.5, 0.75, 1];
  const cutSteps = [0.01, 0.02, 0.03, 0.05];

  const bars = [
    { k: "Observed", label: "Observed loss (history)", v: observed, color: "bg-muted", note: `${int(seg.churned)} customers who left × €${arpu}` },
    { k: "Exposure", label: "At risk next year (projection)", v: atRisk, color: "bg-risk", note: `${int(seg.retained)} remaining × ${pct(seg.churnRate)} churn × €${arpu}` },
    { k: "Recoverable", label: "Hypothetically recoverable", v: recoverable, color: "bg-good", note: `${int(seg.retained)} × ${pct(reach, 0)} reached × ${(effectiveCut * 100).toFixed(1)} pts lower churn × €${arpu}` },
  ];

  return (
    <Section id="revenue" eyebrow="E · Revenue opportunity" title="What churn costs, and what a fix could plausibly win back"
      lede={<p>Three different numbers that are easy to mix up. <b>Observed</b> is money already lost. <b>At risk</b> is what would be lost next year if nothing changes. <b>Recoverable</b> is a scenario: it depends entirely on assumptions you can change below. None is a forecast.</p>}>
      <div className="grid gap-5 lg:grid-cols-[340px_1fr]">
        <Card title="Scenario inputs">
          <div className="space-y-5">
            <div>
              <p className="mb-1.5 text-sm font-medium text-ink-2">Segment</p>
              <Segmented label="Segment" value={segId} onChange={setSegId}
                options={data.segments.map((s) => ({ value: s.id, label: s.id === "S1" ? "Over-sold" : s.id === "S2" ? "Dormant 46+" : s.id === "S3" ? "Single-product" : "Two-product" }))} />
            </div>
            <Slider label="Share of remaining customers reached" value={reach} min={0.1} max={1} step={0.05} onChange={setReach} format={(v) => pct(v, 0)}
              hint="Reached means they got the offer or the call, not that they accepted it." />
            <Slider label="Fall in churn among those reached" value={cut} min={0} max={0.1} step={0.005} onChange={setCut} format={(v) => `${(v * 100).toFixed(1)} pts`}
              hint="Two points is the smallest effect the proposed test is designed to detect." />
            <Slider label="Revenue per customer per year" value={arpu} min={100} max={800} step={10} onChange={setArpu} format={(v) => `€${v}`}
              hint={`Default €${R} is a planning assumption, not measured from this data.`} />
          </div>
        </Card>

        <div className="space-y-5">
          <Card title={`${seg.name}: ${int(seg.customers)} customers, ${pct(seg.churnRate)} churn`}>
            <div className="space-y-4">
              {bars.map((b) => (
                <div key={b.k}>
                  <div className="flex items-baseline justify-between gap-3">
                    <p className="text-sm font-medium text-ink">{b.label}</p>
                    <p className="tabular text-lg font-semibold text-ink">{eur(b.v)}</p>
                  </div>
                  <div className="mt-1.5 h-3.5 w-full rounded bg-canvas">
                    <div className={`h-3.5 rounded ${b.color}`} style={{ width: `${Math.max(0.5, (b.v / maxBar) * 100)}%` }} />
                  </div>
                  <p className="tabular mt-1 text-xs text-ink-3">{b.note}</p>
                </div>
              ))}
            </div>
            <p className="mt-5 rounded-lg bg-canvas px-4 py-3 text-sm leading-relaxed text-ink-2">
              In this scenario about <b className="tabular text-ink">{int(kept)}</b> more customers stay for a year. To break even, the programme would have to cost less than{" "}
              <b className="tabular text-ink">{eur(recoverable / Math.max(1, seg.retained * reach))}</b> for each customer reached.
              {cut > seg.churnRate && " (The fall in churn is capped at the segment's own churn rate.)"}
            </p>
          </Card>

          <Card title="Sensitivity: recoverable revenue per year" sub={`${seg.name}, at €${arpu} per customer. Rows: share reached. Columns: fall in churn.`}>
            <div className="overflow-x-auto">
              <DataTable head={["Reached", ...cutSteps.map((c) => `−${(c * 100).toFixed(0)} pts`)]} align={["l", "r", "r", "r", "r"]}
                rows={reachSteps.map((r) => [pct(r, 0), ...cutSteps.map((c) => eur(seg.retained * r * Math.min(c, seg.churnRate) * arpu))])} />
            </div>
          </Card>
        </div>
      </div>
      <div className="mt-5">
        <Note tone="caution" title="Why these numbers are small, and why that matters">
          The headline loss ({eur(data.kpis.lostRevenue)}) is what churn has already cost and cannot be recovered. A realistic programme wins back a fraction of
          next year's exposure. The scenario also ignores what the programme costs and assumes the fall in churn is caused by the programme, which is exactly what the experiment in section G is built to test.
        </Note>
      </div>
    </Section>
  );
}
