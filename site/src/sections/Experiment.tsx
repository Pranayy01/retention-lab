import { useMemo, useState } from "react";
import { Area, AreaChart, CartesianGrid, ReferenceDot, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { data } from "../lib/data";
import { detectableEffect, nPerArm } from "../lib/stats";
import { eur, int, pct } from "../lib/format";
import { Card, Note, Section, Segmented, Slider } from "../components/ui";
import { C } from "../components/charts";

const E = data.experiment;
const s3 = data.segments.find((s) => s.id === "S3")!;

export function Experiment() {
  const [p1, setP1] = useState(E.baseline);
  const [mde, setMde] = useState(E.mde);
  const [alpha, setAlpha] = useState<"0.05" | "0.1" | "0.01">("0.05");
  const [power, setPower] = useState<"0.8" | "0.9">("0.8");
  const a = Number(alpha), pw = Number(power);

  const n = nPerArm(p1, mde, a, pw);
  const perArmAvailable = Math.floor(E.eligible / 2);
  const feasible = n <= perArmAvailable;
  const detectable = detectableEffect(perArmAvailable, p1, a, pw);

  const curve = useMemo(() => {
    const out: { mde: number; n: number }[] = [];
    for (let d = 0.01; d <= 0.0801; d += 0.0025) out.push({ mde: +d.toFixed(4), n: nPerArm(p1, d, a, pw) });
    return out;
  }, [p1, a, pw]);

  const presets = [
    { label: `Bank-wide ${pct(E.baseline)}`, v: E.baseline },
    { label: `Segment ${pct(E.segmentChurn)}`, v: E.segmentChurn },
    { label: `All single-product ${pct(E.singleProductChurn)}`, v: E.singleProductChurn },
  ];
  const breakeven = (s3.retained * E.mde * data.meta.revenuePerCustomer) / s3.retained;

  return (
    <Section id="experiment" eyebrow="G · Experimentation lab" title="Testing the second-product bet before rolling it out"
      lede={<p>The data shows that single-product customers leave more often. It cannot show that giving them a second product would make them stay: people who choose a second product may simply be more committed already. A randomised test answers that.</p>}>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Test design">
          <dl className="space-y-3.5 text-sm leading-relaxed">
            {[
              ["Hypothesis", "H0: 12-month churn is the same in both groups. H1: it differs (two-sided test). We want to detect a 2-point fall."],
              ["Eligible population", `Single-product customers still with the bank, excluding the dormant 46+ segment (which gets its own test): ${int(E.eligible)} customers in this data.`],
              ["Treatment", `One fee-free, personalised offer of a product the customer does not hold, after a suitability and consent check. ${pct(E.eligibleWithCard, 0)} already have a credit card, so the default offer is a savings pot.`],
              ["Control", "Business as usual, and blocked from the offer on every channel."],
              ["Randomisation", `By customer, balanced by country, age band and zero balance (${pct(E.eligibleZeroBalance, 0)} of eligible customers have a zero balance).`],
              ["Primary metric", "12-month churn."],
              ["Secondary metrics", "Second-product take-up within 90 days; Engagement Momentum at 90 days."],
              ["Guardrails", "Moves to 3+ products, complaints, cancellations within 90 days, opt-outs, cost per retained customer."],
              ["Duration", "2-week pilot on 1% to check the plumbing, 6 weeks of enrolment, then 12 months of observation, read once at the end. Guardrails reviewed monthly."],
              ["Decision rule", `Ship if churn falls significantly, no guardrail is breached, and the offer costs less than about ${eur(breakeven)} per customer (the value of a 2-point fall at €${data.meta.revenuePerCustomer} a year).`],
            ].map(([k, v]) => (
              <div key={k} className="grid gap-1 sm:grid-cols-[150px_1fr]">
                <dt className="font-semibold text-ink">{k}</dt><dd className="text-ink-2">{v}</dd>
              </div>
            ))}
          </dl>
        </Card>

        <div className="space-y-5">
          <Card title="Sample-size calculator" sub="Two-sided test of two proportions, without continuity correction. The same formula the Python pipeline uses.">
            <div className="space-y-5">
              <div>
                <Slider label="Baseline churn in control" value={p1} min={0.05} max={0.5} step={0.001} onChange={setP1} format={(v) => pct(v)} />
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {presets.map((p) => (
                    <button key={p.label} onClick={() => setP1(p.v)} aria-pressed={Math.abs(p1 - p.v) < 1e-9}
                      className={`rounded-full px-2.5 py-1 text-[0.75rem] font-medium ring-1 ring-inset ${Math.abs(p1 - p.v) < 1e-9 ? "bg-navy text-white ring-navy" : "bg-white text-ink-2 ring-line hover:ring-ink-3"}`}>{p.label}</button>
                  ))}
                </div>
              </div>
              <Slider label="Minimum detectable effect" value={mde} min={0.005} max={0.08} step={0.0025} onChange={setMde} format={(v) => `${(v * 100).toFixed(2).replace(/\.?0+$/, "")} pts`} />
              <div className="flex flex-wrap gap-6">
                <div><p className="mb-1.5 text-sm font-medium text-ink-2">Significance (α)</p>
                  <Segmented label="Significance level" value={alpha} onChange={setAlpha} options={[{ value: "0.1", label: "0.10" }, { value: "0.05", label: "0.05" }, { value: "0.01", label: "0.01" }]} /></div>
                <div><p className="mb-1.5 text-sm font-medium text-ink-2">Power</p>
                  <Segmented label="Power" value={power} onChange={setPower} options={[{ value: "0.8", label: "80%" }, { value: "0.9", label: "90%" }]} /></div>
              </div>
            </div>
            <div className="mt-6 grid grid-cols-2 gap-3" aria-live="polite">
              <div className="rounded-lg bg-canvas p-4">
                <p className="text-[0.8rem] text-ink-3">Customers per group</p>
                <p className="tabular mt-1 text-3xl font-semibold text-ink">{Number.isFinite(n) ? int(n) : "–"}</p>
                <p className="tabular text-[0.8rem] text-ink-3">{Number.isFinite(n) ? `${int(2 * n)} in total` : "Effect larger than baseline"}</p>
              </div>
              <div className={`rounded-lg p-4 ${feasible ? "bg-[#e3f5ef]" : "bg-[#fdeee6]"}`}>
                <p className="text-[0.8rem] text-ink-3">Available per group here</p>
                <p className="tabular mt-1 text-3xl font-semibold text-ink">{int(perArmAvailable)}</p>
                <p className="text-[0.8rem] font-medium" style={{ color: feasible ? "#00614a" : "#9a3d0c" }}>{feasible ? "Enough customers" : `Not enough: can detect ≈${(detectable * 100).toFixed(1)} pts`}</p>
              </div>
            </div>
          </Card>

          <Card title="How sample size grows as the effect shrinks" sub={`Per-group customers needed at a ${pct(p1)} baseline. Below the dashed line, this dataset has enough customers.`}>
            <div style={{ height: 220 }} role="img" aria-label={`Sample size curve. ${int(nPerArm(p1, 0.02, a, pw))} per group for 2 points; ${int(nPerArm(p1, 0.05, a, pw))} for 5 points.`}>
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={curve} margin={{ top: 10, right: 12, bottom: 0, left: 4 }}>
                  <CartesianGrid vertical={false} stroke={C.line} />
                  <XAxis dataKey="mde" type="number" domain={[0.01, 0.08]} tickFormatter={(v) => `${Math.round(v * 100)} pts`} tickLine={false} axisLine={{ stroke: C.line }} ticks={[0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08]} />
                  <YAxis scale="log" domain={[100, 40000]} allowDataOverflow tickFormatter={(v) => (v >= 1000 ? `${v / 1000}k` : String(v))} ticks={[300, 1000, 3000, 10000, 30000]} tickLine={false} axisLine={false} width={40} />
                  <Tooltip formatter={(v: unknown) => [int(Number(v)), "Per group"]} labelFormatter={(l: unknown) => `Effect ${(Number(l) * 100).toFixed(2)} pts`} />
                  <ReferenceLine y={perArmAvailable} stroke={C.navy} strokeDasharray="4 4" label={{ value: `Available: ${int(perArmAvailable)}`, position: "insideTopRight", fill: C.ink3, fontSize: 11 }} />
                  <Area type="monotone" dataKey="n" stroke={C.data} strokeWidth={2} fill={C.data} fillOpacity={0.08} isAnimationActive={false} />
                  {mde >= 0.01 && mde <= 0.08 && Number.isFinite(n) && <ReferenceDot x={mde} y={n} r={5} fill={C.data} stroke="#fff" strokeWidth={2} />}
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <Note title="The honest constraint">
          With the default inputs the test needs {int(E.nPerArm)} customers per group, but this dataset has {int(E.eligible)} eligible customers in total.
          If the data is a sample of a larger bank, run the test on the full eligible base. If it is the whole bank, either accept a ≈{(detectableEffect(perArmAvailable, E.baseline) * 100).toFixed(1)}-point target,
          or decide on faster signals (take-up, Engagement Momentum) and use churn to confirm.
        </Note>
        <Note tone="caution" title="The risk this test must watch">
          This is a cross-sell, and customers with 3+ products churn at {pct(data.segments.find((s) => s.id === "S1")!.churnRate, 0)}. Safeguards: fee-free products only, a suitability and consent check,
          an easy cooling-off option, and a hard stop at two products. Moves to 3+ products are a guardrail, not a success.
        </Note>
      </div>
    </Section>
  );
}
