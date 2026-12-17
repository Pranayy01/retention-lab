import { Bar, BarChart, CartesianGrid, Cell, LabelList, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { pct, int } from "../lib/format";
import { DataTable, Legend } from "./ui";

export const C = { data: "#257de0", risk: "#f47230", good: "#00a37a", muted: "#aab4be", ink3: "#6b7785", line: "#e3e8ee", navy: "#1f3864" };

export type RateDatum = { label: string; n: number; churned: number; rate: number; ci: [number, number] };

/** Colour = what the 95% interval says relative to a reference rate. Small groups are greyed. */
export function rateTone(d: RateDatum, ref: number, minN = 30): "above" | "below" | "similar" | "small" {
  if (d.n < minN || !Number.isFinite(d.rate)) return "small";
  if (d.ci[0] > ref) return "above";
  if (d.ci[1] < ref) return "below";
  return "similar";
}
const toneColor = { above: C.risk, below: C.good, similar: C.data, small: C.muted } as const;

export const rateLegend = (refLabel: string) => [
  { color: C.risk, label: `Higher than ${refLabel} (95% CI)` },
  { color: C.data, label: "Not clearly different" },
  { color: C.good, label: `Lower than ${refLabel} (95% CI)` },
  { color: C.muted, label: "Fewer than 30 customers" },
];

function RateTip({ active, payload }: { active?: boolean; payload?: { payload: RateDatum & { display: string } }[] }) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <div className="rounded-lg border border-line bg-white px-3 py-2 text-xs shadow-lg">
      <p className="font-semibold text-ink">{d.display}</p>
      <p className="tabular mt-1 text-ink-2"><b className="text-ink">{pct(d.rate)}</b> churned · {int(d.churned)} of {int(d.n)}</p>
      {d.n > 0 && <p className="tabular text-ink-3">95% CI {pct(d.ci[0])} – {pct(d.ci[1])}</p>}
    </div>
  );
}

/** Vertical bar chart of churn rates with a dashed reference line and direct value labels. */
export function RateBars({ data, reference, refLabel, height = 260, labelFor = (s: string) => s, showLabels = true, yMax }:
  { data: RateDatum[]; reference: number; refLabel: string; height?: number; labelFor?: (s: string) => string; showLabels?: boolean; yMax?: number }) {
  const rows = data.map((d) => ({ ...d, display: labelFor(d.label), tone: rateTone(d, reference), value: Number.isFinite(d.rate) ? d.rate : 0 }));
  const raw = yMax ?? Math.max(reference, ...rows.map((r) => r.value)) * 1.12;
  const step = raw > 0.5 ? 0.25 : raw > 0.2 ? 0.1 : 0.05;
  const top = Math.min(1, Math.ceil(raw / step - 1e-9) * step);
  const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => +(i * step).toFixed(2));
  return (
    <div>
      <div style={{ height }} role="img" aria-label={`Churn rate by group. ${rows.map((r) => `${r.display}: ${pct(r.rate)}`).join("; ")}`}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 22, right: 8, bottom: 0, left: 0 }} barCategoryGap="22%">
            <CartesianGrid vertical={false} stroke={C.line} />
            <XAxis dataKey="display" tickLine={false} axisLine={{ stroke: C.line }} interval={0} tick={{ fontSize: 12 }} />
            <YAxis tickFormatter={(v) => `${Math.round(v * 100)}%`} tickLine={false} axisLine={false} domain={[0, top]} ticks={ticks} width={44} />
            <Tooltip content={<RateTip />} cursor={{ fill: "rgba(31,56,100,0.06)" }} />
            <ReferenceLine y={reference} stroke={C.navy} strokeDasharray="4 4" strokeWidth={1.5} ifOverflow="extendDomain" />
            <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={56} isAnimationActive={false}>
              {rows.map((r) => <Cell key={r.label} fill={toneColor[r.tone]} />)}
              {showLabels && <LabelList dataKey="value" position="top" formatter={(v: unknown) => pct(Number(v), 0)} style={{ fill: "#3d4b5c", fontSize: 11, fontWeight: 600 }} />}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-3"><Legend items={[...rateLegend(refLabel.toLowerCase()), { color: C.navy, label: `${refLabel} (${pct(reference)})`, shape: "line" }]} /></div>
    </div>
  );
}

export function RateTable({ data, labelFor = (s: string) => s, groupHead = "Group" }: { data: RateDatum[]; labelFor?: (s: string) => string; groupHead?: string }) {
  return (
    <DataTable head={[groupHead, "Customers", "Churned", "Churn rate", "95% CI"]} align={["l", "r", "r", "r", "r"]}
      rows={data.map((d) => [labelFor(d.label), int(d.n), int(d.churned), pct(d.rate), d.n ? `${pct(d.ci[0])} – ${pct(d.ci[1])}` : "–"])} />
  );
}
