import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { data } from "../lib/data";
import { rateBy } from "../lib/stats";
import { eur, int, pct, times } from "../lib/format";
import { valueLabel } from "../lib/labels";
import { Badge, ChartFrame, DataTable, Section, Stat } from "../components/ui";
import { C, RateBars, RateTable } from "../components/charts";

const k = data.kpis;
const R = data.meta.revenuePerCustomer;

export function Hero() {
  const byProd = rateBy("products", {});
  const one = byProd[0], two = byProd[1];
  return (
    <header id="top" className="relative overflow-hidden bg-navy text-white">
      <div aria-hidden className="pointer-events-none absolute inset-0 opacity-[0.07]" style={{ backgroundImage: "radial-gradient(circle at 1px 1px, white 1px, transparent 0)", backgroundSize: "22px 22px" }} />
      <div className="relative mx-auto max-w-6xl px-5 pb-16 pt-24 sm:px-8 sm:pb-20 sm:pt-28">
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#a9c3e8]">Product analytics case study</p>
        <h1 className="mt-3 max-w-3xl text-4xl font-semibold leading-[1.08] tracking-tight sm:text-[3.4rem]">The Retention Lab</h1>
        <p className="mt-5 max-w-2xl text-lg leading-relaxed text-[#d5e1f2]">
          Why do bank customers leave, and which product changes could keep them? An investigation of {int(k.customers)} customers
          of a European retail bank, checked against a second, independent bank and turned into tested, measurable product bets.
        </p>
        <div className="mt-8 grid max-w-3xl gap-3 sm:grid-cols-3">
          {[
            ["Churn rate", pct(k.churnRate), `${int(k.churned)} of ${int(k.customers)} customers left`],
            ["Single-product churn", times(one.rate / two.rate), `${pct(one.rate)} vs ${pct(two.rate)} with two products`],
            ["Revenue lost (illustrative)", eur(k.lostRevenue), `at an assumed €${R} a customer per year`],
          ].map(([l, v, n]) => (
            <div key={l} className="rounded-xl bg-white/[0.07] p-4 ring-1 ring-inset ring-white/15">
              <p className="text-[0.78rem] text-[#a9c3e8]">{l}</p>
              <p className="tabular mt-1 text-2xl font-semibold">{v}</p>
              <p className="mt-1 text-[0.78rem] leading-snug text-[#c3d3ea]">{n}</p>
            </div>
          ))}
        </div>
        <p className="mt-8 max-w-2xl text-[0.8rem] leading-relaxed text-[#a9c3e8]">
          Built on public teaching datasets that are probably synthetic or anonymised, not real customers of any named bank. Every figure on this page
          is calculated by the project's open Python and SQL pipeline. Patterns here are associations; only the proposed experiments can show cause.
        </p>
      </div>
    </header>
  );
}

export function Dashboard() {
  const byProd = rateBy("products", {});
  const byGeo = rateBy("geography", {});
  const byAct = rateBy("active", {});
  const segs = data.segments;
  const s3 = segs.find((s) => s.id === "S3")!;
  const de = byGeo.find((g) => g.label === "Germany")!, fr = byGeo.find((g) => g.label === "France")!;
  const shareRows = segs.map((s) => ({ label: s.name, short: valueLabel("segment", s.id), value: s.shareOfChurn, customers: s.share, id: s.id }));

  return (
    <Section id="dashboard" eyebrow="B · Executive dashboard" title="One in five customers left. Most of them held a single product."
      lede={<p>The headline numbers, then the few patterns that explain most of the churn. Revenue figures use an assumed €{R} of revenue per customer per year, a planning figure rather than one measured from this data.</p>}>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Customers analysed" value={int(k.customers)} note={`${pct(k.activeShare, 0)} flagged as active members`} />
        <Stat label="Churned" value={pct(k.churnRate)} note={`${int(k.churned)} customers closed their accounts`} tone="risk" />
        <Stat label="Observed revenue lost" value={eur(k.lostRevenue)} note={`${int(k.churned)} churned × €${R} (illustrative)`} tone="risk" />
        <Stat label="At risk next year" value={eur(k.atRiskRevenue)} note="Remaining customers × their segment's churn rate × €350" />
      </div>

      <div className="mt-6 grid gap-5 lg:grid-cols-2">
        <ChartFrame title="Churn by number of products held"
          sub={`One product: ${pct(byProd[0].rate)}. Two products: ${pct(byProd[1].rate)}. Three or more: almost everyone left.`}
          chart={<RateBars data={byProd} reference={k.churnRate} refLabel="Bank average" labelFor={(v) => valueLabel("products", v)} />}
          table={<RateTable data={byProd} labelFor={(v) => valueLabel("products", v)} groupHead="Products" />}
          footer={`Only ${int(byProd[2].n + byProd[3].n)} customers hold 3 or 4 products, so the cliff is real in this data but small in money. It does not appear at a second bank (see Evidence).`} />

        <ChartFrame title="Where the churners came from"
          sub={`Single-product customers are ${pct(s3.share, 0)} of the bank but ${pct(s3.shareOfChurn, 0)} of everyone who left.`}
          chart={
            <div style={{ height: 300 }} role="img" aria-label={shareRows.map((r) => `${r.label}: ${pct(r.value)} of churners, ${pct(r.customers)} of customers`).join("; ")}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={shareRows} layout="vertical" margin={{ top: 4, right: 52, bottom: 0, left: 8 }} barCategoryGap="28%">
                  <CartesianGrid horizontal={false} stroke={C.line} />
                  <XAxis type="number" tickFormatter={(v) => `${Math.round(v * 100)}%`} domain={[0, 0.6]} tickLine={false} axisLine={false} />
                  <YAxis type="category" dataKey="short" width={110} tickLine={false} axisLine={false} tick={{ fontSize: 12 }} />
                  <Tooltip cursor={{ fill: "rgba(31,56,100,0.06)" }} formatter={(v: unknown, n: unknown) => [pct(Number(v)), n === "value" ? "Share of churners" : "Share of customers"]} labelFormatter={(l: unknown) => String(l)} />
                  <Bar dataKey="customers" fill={C.muted} radius={[0, 4, 4, 0]} maxBarSize={14} isAnimationActive={false} name="Share of customers">
                    <LabelList dataKey="customers" position="right" formatter={(v: unknown) => pct(Number(v), 0)} style={{ fill: C.ink3, fontSize: 11 }} />
                  </Bar>
                  <Bar dataKey="value" radius={[0, 4, 4, 0]} maxBarSize={14} isAnimationActive={false} name="Share of churners">
                    {shareRows.map((r) => <Cell key={r.id} fill={r.id === "S3" ? C.risk : C.data} />)}
                    <LabelList dataKey="value" position="right" formatter={(v: unknown) => pct(Number(v), 0)} style={{ fill: "#3d4b5c", fontSize: 11, fontWeight: 600 }} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          }
          table={<DataTable head={["Segment", "Share of customers", "Share of churners", "Churn rate"]} align={["l", "r", "r", "r"]}
            rows={segs.map((s) => [s.name, pct(s.share), pct(s.shareOfChurn), pct(s.churnRate)])} />}
          footer={<span>Grey bar: share of all customers. Coloured bar: share of all churners. Segments are defined in section D.</span>} />
      </div>

      <div className="mt-5 grid gap-4 md:grid-cols-3">
        {[
          { t: "Products", v: `${pct(byProd[0].rate)} vs ${pct(byProd[1].rate)}`, b: `Single-product customers churn ${times(byProd[0].rate / byProd[1].rate)} as often as two-product customers, and the gap holds within every age group and country.`, tag: <Badge tone="good">Replicates at a second bank</Badge> },
          { t: "Activity × age", v: `${pct(byAct[0].rate)} vs ${pct(byAct[1].rate)}`, b: `Inactive members churn far more than active ones, and the gap widens sharply from age 46. Inactive customers aged 46+ with one or two products churn at ${pct(segs.find((x) => x.id === "S2")!.churnRate, 0)}.`, tag: <Badge tone="good">Inactivity signal replicates</Badge> },
          { t: "Country", v: `${pct(de.rate)} vs ${pct(fr.rate)}`, b: `German customers churn ${times(de.rate / fr.rate)} as often as French customers, even with the same number of products. Germany also has no zero balances, so part of the gap may come from how accounts are recorded.`, tag: <Badge tone="warn">Cannot be checked elsewhere</Badge> },
        ].map((x) => (
          <div key={x.t} className="rounded-xl border border-line bg-white p-5">
            <div className="flex items-center justify-between gap-2"><p className="text-sm font-semibold text-ink">{x.t}</p>{x.tag}</div>
            <p className="tabular mt-2 text-xl font-semibold text-ink">{x.v}</p>
            <p className="mt-2 text-sm leading-relaxed text-ink-2">{x.b}</p>
          </div>
        ))}
      </div>
    </Section>
  );
}
