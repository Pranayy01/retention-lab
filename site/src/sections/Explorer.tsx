import { useMemo, useState } from "react";
import { data, type DimName } from "../lib/data";
import { crossTab, overall, rateBy, wilson, type Filters } from "../lib/stats";
import { int, pct } from "../lib/format";
import { DIM_LABEL, dimValues, valueLabel } from "../lib/labels";
import { ChartFrame, DataTable, Note, Section } from "../components/ui";
import { RateBars, RateTable } from "../components/charts";

const FILTER_DIMS: DimName[] = ["products", "active", "age", "geography", "gender", "balance", "card"];
const BREAKDOWN: DimName[] = ["products", "age", "active", "geography", "gender", "balance", "tenure", "card"];
const HEAT_DIMS: DimName[] = ["age", "products", "active", "geography", "balance", "gender", "card"];

function Chips({ dim, selected, onToggle }: { dim: DimName; selected: number[]; onToggle: (i: number) => void }) {
  return (
    <fieldset>
      <legend className="mb-1.5 text-[0.75rem] font-semibold uppercase tracking-wide text-ink-3">{DIM_LABEL[dim]}</legend>
      <div className="flex flex-wrap gap-1.5">
        {dimValues(dim).map(({ i, label }) => {
          const on = selected.includes(i);
          return (
            <button key={i} aria-pressed={on} onClick={() => onToggle(i)}
              className={`rounded-full px-2.5 py-1 text-[0.8rem] font-medium ring-1 ring-inset transition-colors focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-navy ${on ? "bg-navy text-white ring-navy" : "bg-white text-ink-2 ring-line hover:ring-ink-3"}`}>
              {label}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}

/** Sequential single-hue scale (light → dark navy) for the heatmap. */
function heat(rate: number) {
  const t = Math.min(1, rate / 0.8);
  const a = [234, 240, 248], b = [31, 56, 100];
  const c = a.map((x, i) => Math.round(x + (b[i] - x) * t));
  return { bg: `rgb(${c.join(",")})`, fg: t > 0.45 ? "#fff" : "#0f1b2d" };
}

export function Explorer() {
  const [filters, setFilters] = useState<Filters>({});
  const [by, setBy] = useState<DimName>("age");
  const [rowDim, setRowDim] = useState<DimName>("age");
  const [colDim, setColDim] = useState<DimName>("active");

  const toggle = (dim: DimName, i: number) =>
    setFilters((f) => {
      const cur = f[dim] ?? [];
      const next = cur.includes(i) ? cur.filter((x) => x !== i) : [...cur, i];
      return { ...f, [dim]: next };
    });
  const active = Object.values(filters).some((v) => v && v.length);

  const pop = useMemo(() => overall(filters), [filters]);
  const breakdown = useMemo(() => rateBy(by, filters), [by, filters]);
  const ct = useMemo(() => crossTab(rowDim, colDim, filters), [rowDim, colDim, filters]);
  const ci = wilson(pop.churned, pop.n);
  const rows = data.dims[rowDim], cols = data.dims[colDim];
  const filterSummary = FILTER_DIMS.filter((d) => filters[d]?.length).map((d) => `${DIM_LABEL[d]}: ${filters[d]!.map((i) => valueLabel(d, data.dims[d][i])).join(" or ")}`).join(" · ");

  return (
    <Section id="explorer" eyebrow="C · Behaviour explorer" title="Slice the customer base yourself"
      lede={<p>Pick any combination of filters. Every rate is recalculated from customer-level counts, with a 95% interval, so small groups show how uncertain they are. Picking two values in one filter includes either.</p>}>
      <div className="grid gap-5 lg:grid-cols-[300px_1fr]">
        <aside className="h-fit rounded-xl border border-line bg-white p-5 lg:sticky lg:top-20" aria-label="Filters">
          <div className="flex items-center justify-between">
            <p className="text-sm font-semibold text-ink">Filters</p>
            <button onClick={() => setFilters({})} disabled={!active} className="text-[0.8rem] font-medium text-navy underline-offset-2 hover:underline disabled:cursor-default disabled:text-ink-3 disabled:no-underline">Reset</button>
          </div>
          <div className="mt-4 space-y-4">
            {FILTER_DIMS.map((d) => <Chips key={d} dim={d} selected={filters[d] ?? []} onToggle={(i) => toggle(d, i)} />)}
          </div>
        </aside>

        <div className="min-w-0 space-y-5">
          <div className="grid gap-4 rounded-xl border border-line bg-white p-5 sm:grid-cols-3" aria-live="polite">
            <div>
              <p className="text-[0.8rem] text-ink-3">Customers in selection</p>
              <p className="tabular mt-1 text-2xl font-semibold text-ink">{int(pop.n)}</p>
              <p className="tabular text-[0.8rem] text-ink-3">{pct(pop.n / data.kpis.customers)} of the bank</p>
            </div>
            <div>
              <p className="text-[0.8rem] text-ink-3">Churn rate</p>
              <p className="tabular mt-1 text-2xl font-semibold text-ink">{pct(pop.rate)}</p>
              <p className="tabular text-[0.8rem] text-ink-3">{pop.n ? `95% CI ${pct(ci[0])} – ${pct(ci[1])}` : "No customers match"}</p>
            </div>
            <div>
              <p className="text-[0.8rem] text-ink-3">Compared with the bank ({pct(data.kpis.churnRate)})</p>
              <p className="tabular mt-1 text-2xl font-semibold text-ink">{pop.n ? `${pop.rate >= data.kpis.churnRate ? "+" : "−"}${(Math.abs(pop.rate - data.kpis.churnRate) * 100).toFixed(1)} pts` : "–"}</p>
              <p className="text-[0.8rem] text-ink-3">{!pop.n ? "" : ci[0] > data.kpis.churnRate ? "Clearly higher" : ci[1] < data.kpis.churnRate ? "Clearly lower" : "Not clearly different"}</p>
            </div>
            {active && <p className="text-[0.8rem] text-ink-3 sm:col-span-3">Showing: {filterSummary}</p>}
          </div>

          <ChartFrame
            title={<span>Churn by <label className="sr-only" htmlFor="by">Break down by</label>
              <select id="by" value={by} onChange={(e) => setBy(e.target.value as DimName)} className="ml-1 rounded-md border border-line bg-white px-2 py-1 text-[0.95rem] font-semibold text-navy">
                {BREAKDOWN.map((d) => <option key={d} value={d}>{DIM_LABEL[d].toLowerCase()}</option>)}
              </select></span>}
            sub="Bars are coloured against the churn rate of your current selection: orange only when the 95% interval sits above it."
            chart={pop.n ? <RateBars data={breakdown} reference={pop.rate} refLabel="Selection" labelFor={(v) => valueLabel(by, v)} showLabels={by !== "tenure"} /> : <p className="py-16 text-center text-sm text-ink-3">No customers match these filters.</p>}
            table={<RateTable data={breakdown} labelFor={(v) => valueLabel(by, v)} groupHead={DIM_LABEL[by]} />}
            footer="Filters on the dimension you break down by are ignored for this chart, so every bar stays visible." />

          <ChartFrame
            title="Two dimensions at once"
            sub="Darker cells churn more. Cells with fewer than 30 customers are hatched: treat them as anecdotes."
            chart={
              <div>
                <div className="mb-3 flex flex-wrap items-center gap-2 text-sm text-ink-2">
                  <label htmlFor="rows">Rows</label>
                  <select id="rows" value={rowDim} onChange={(e) => { const v = e.target.value as DimName; if (v !== colDim) setRowDim(v); }} className="rounded-md border border-line bg-white px-2 py-1">
                    {HEAT_DIMS.filter((d) => d !== colDim).map((d) => <option key={d} value={d}>{DIM_LABEL[d]}</option>)}
                  </select>
                  <label htmlFor="cols" className="ml-2">Columns</label>
                  <select id="cols" value={colDim} onChange={(e) => { const v = e.target.value as DimName; if (v !== rowDim) setColDim(v); }} className="rounded-md border border-line bg-white px-2 py-1">
                    {HEAT_DIMS.filter((d) => d !== rowDim).map((d) => <option key={d} value={d}>{DIM_LABEL[d]}</option>)}
                  </select>
                </div>
                <div className="overflow-x-auto">
                  <table className="tabular w-full border-separate border-spacing-[3px] text-sm">
                    <thead><tr><th className="sr-only">{DIM_LABEL[rowDim]}</th>{cols.map((c) => <th key={c} scope="col" className="px-2 pb-1 text-center text-[0.78rem] font-medium text-ink-3">{valueLabel(colDim, c)}</th>)}</tr></thead>
                    <tbody>
                      {rows.map((r, ri) => (
                        <tr key={r}>
                          <th scope="row" className="w-24 whitespace-nowrap pr-2 text-left text-[0.8rem] font-medium text-ink-2">{valueLabel(rowDim, r)}</th>
                          {cols.map((c, cj) => {
                            const n = ct.n[ri][cj], kk = ct.k[ri][cj], rate = n ? kk / n : NaN;
                            const small = n < 30, h = heat(rate || 0);
                            return (
                              <td key={c} title={`${valueLabel(rowDim, r)} · ${valueLabel(colDim, c)}: ${n ? pct(rate) : "–"} churn (${int(kk)} of ${int(n)})`}
                                className="h-12 min-w-16 rounded-md text-center align-middle"
                                style={n === 0 ? { background: "#f6f7f9", color: "#6b7785" } : small ? { background: `repeating-linear-gradient(45deg, ${h.bg}, ${h.bg} 4px, #ffffff 4px, #ffffff 7px)`, color: "#0f1b2d" } : { background: h.bg, color: h.fg }}>
                                <span className="block text-[0.85rem] font-semibold">{n ? pct(rate, 0) : "–"}</span>
                                <span className="block text-[0.68rem] opacity-80">n={int(n)}</span>
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="mt-3 flex items-center gap-2 text-xs text-ink-3">
                  <span>0%</span><span className="h-2 w-40 rounded" style={{ background: `linear-gradient(90deg, ${heat(0).bg}, ${heat(0.8).bg})` }} /><span>80%+</span>
                </div>
              </div>
            }
            table={<DataTable head={[DIM_LABEL[rowDim], DIM_LABEL[colDim], "Customers", "Churned", "Churn rate"]} align={["l", "l", "r", "r", "r"]}
              rows={rows.flatMap((r, ri) => cols.map((c, cj) => [valueLabel(rowDim, r), valueLabel(colDim, c), int(ct.n[ri][cj]), int(ct.k[ri][cj]), ct.n[ri][cj] ? pct(ct.k[ri][cj] / ct.n[ri][cj]) : "–"]))} />} />

          <Note tone="caution" title="Reading this explorer">
            These are raw churn rates, not effects. A slice can look risky because of something else it contains: for example, many inactive customers are
            also older. The model in section H separates the factors; the experiments in section G are the only way to show that changing one would change churn.
          </Note>
        </div>
      </div>
    </Section>
  );
}
