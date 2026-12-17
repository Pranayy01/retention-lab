import { useState, type ReactNode } from "react";

export function Section({ id, eyebrow, title, lede, children }: { id: string; eyebrow: string; title: string; lede?: ReactNode; children: ReactNode }) {
  return (
    <section id={id} className="border-t border-line py-16 sm:py-20" aria-labelledby={`${id}-title`}>
      <div className="mx-auto max-w-6xl px-5 sm:px-8">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-navy">{eyebrow}</p>
        <h2 id={`${id}-title`} className="mt-2 max-w-3xl text-2xl font-semibold tracking-tight text-ink sm:text-[2rem] sm:leading-tight">{title}</h2>
        {lede && <div className="mt-4 max-w-3xl text-[1.02rem] leading-relaxed text-ink-2">{lede}</div>}
        <div className="mt-10">{children}</div>
      </div>
    </section>
  );
}

export function Card({ children, className = "", title, sub, footer }: { children: ReactNode; className?: string; title?: ReactNode; sub?: ReactNode; footer?: ReactNode }) {
  return (
    <div className={`rounded-xl border border-line bg-white p-5 shadow-[0_1px_2px_rgba(15,27,45,0.04)] sm:p-6 ${className}`}>
      {title && <h3 className="text-[0.98rem] font-semibold leading-snug text-ink">{title}</h3>}
      {sub && <p className="mt-1 text-sm leading-relaxed text-ink-3">{sub}</p>}
      <div className={title || sub ? "mt-4" : ""}>{children}</div>
      {footer && <div className="mt-4 border-t border-line pt-3 text-xs leading-relaxed text-ink-3">{footer}</div>}
    </div>
  );
}

export function Stat({ label, value, note, tone = "ink" }: { label: string; value: string; note?: ReactNode; tone?: "ink" | "risk" | "good" }) {
  const bar = tone === "risk" ? "bg-risk" : tone === "good" ? "bg-good" : "bg-navy";
  return (
    <div className="relative overflow-hidden rounded-xl border border-line bg-white p-5">
      <span className={`absolute inset-y-0 left-0 w-1 ${bar}`} aria-hidden />
      <p className="text-[0.8rem] font-medium text-ink-3">{label}</p>
      <p className="tabular mt-1.5 text-[1.9rem] font-semibold leading-none tracking-tight text-ink">{value}</p>
      {note && <p className="mt-2.5 text-[0.8rem] leading-snug text-ink-3">{note}</p>}
    </div>
  );
}

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "risk" | "good" | "navy" | "warn" }) {
  const cls = {
    neutral: "bg-canvas text-ink-2 ring-line",
    risk: "bg-[#fdeee6] text-[#9a3d0c] ring-[#f6c9b0]",
    good: "bg-[#e3f5ef] text-[#00614a] ring-[#a6dcc9]",
    navy: "bg-navy-soft text-navy ring-[#c9d6ea]",
    warn: "bg-[#fff6dc] text-[#7a5a00] ring-[#f1dd9c]",
  }[tone];
  return <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-[0.72rem] font-medium ring-1 ring-inset ${cls}`}>{children}</span>;
}

export function Note({ children, tone = "info", title }: { children: ReactNode; tone?: "info" | "caution"; title?: string }) {
  const cls = tone === "caution" ? "border-[#f1dd9c] bg-[#fffaeb]" : "border-[#c9d6ea] bg-navy-soft";
  return (
    <div className={`rounded-lg border px-4 py-3 text-sm leading-relaxed text-ink-2 ${cls}`} role="note">
      {title && <p className="mb-0.5 font-semibold text-ink">{title}</p>}
      {children}
    </div>
  );
}

/** Segmented control; keyboard-accessible radio group. */
export function Segmented<T extends string>({ value, options, onChange, label }: { value: T; options: { value: T; label: string }[]; onChange: (v: T) => void; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex flex-wrap gap-1 rounded-lg bg-canvas p-1 ring-1 ring-inset ring-line">
      {options.map((o) => (
        <button key={o.value} role="radio" aria-checked={value === o.value} onClick={() => onChange(o.value)}
          className={`rounded-md px-3 py-1.5 text-[0.82rem] font-medium transition-colors focus-visible:outline-2 focus-visible:outline-navy ${value === o.value ? "bg-white text-ink shadow-sm ring-1 ring-line" : "text-ink-3 hover:text-ink"}`}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Slider({ label, value, min, max, step, onChange, format, hint }: { label: string; value: number; min: number; max: number; step: number; onChange: (v: number) => void; format: (v: number) => string; hint?: string }) {
  const id = label.replace(/\W+/g, "-").toLowerCase();
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor={id} className="text-sm font-medium text-ink-2">{label}</label>
        <span className="tabular text-sm font-semibold text-ink">{format(value)}</span>
      </div>
      <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} className="mt-2 w-full" />
      {hint && <p className="mt-1 text-xs text-ink-3">{hint}</p>}
    </div>
  );
}

/** A chart card with a "Table" toggle: every chart has an accessible data view. */
export function ChartFrame({ title, sub, chart, table, footer, className = "" }: { title: ReactNode; sub?: ReactNode; chart: ReactNode; table: ReactNode; footer?: ReactNode; className?: string }) {
  const [view, setView] = useState<"chart" | "table">("chart");
  return (
    <Card className={className} footer={footer}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="text-[0.98rem] font-semibold leading-snug text-ink">{title}</h3>
          {sub && <p className="mt-1 text-sm leading-relaxed text-ink-3">{sub}</p>}
        </div>
        <Segmented label="View as" value={view} onChange={setView} options={[{ value: "chart", label: "Chart" }, { value: "table", label: "Table" }]} />
      </div>
      <div className="mt-4">{view === "chart" ? chart : <div className="overflow-x-auto">{table}</div>}</div>
    </Card>
  );
}

export function DataTable({ head, rows, align }: { head: string[]; rows: ReactNode[][]; align?: ("l" | "r")[] }) {
  return (
    <table className="tabular w-full border-collapse text-sm">
      <thead>
        <tr>{head.map((h, i) => <th key={i} scope="col" className={`border-b border-line px-2 py-2 text-[0.75rem] font-semibold uppercase tracking-wide text-ink-3 ${align?.[i] === "r" ? "text-right" : "text-left"}`}>{h}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i} className="border-b border-line/70 last:border-0">
            {r.map((c, j) => <td key={j} className={`px-2 py-2 align-top text-ink-2 ${align?.[j] === "r" ? "text-right" : ""}`}>{c}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function Legend({ items }: { items: { color: string; label: string; shape?: "square" | "line" }[] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-ink-3">
      {items.map((i) => (
        <li key={i.label} className="flex items-center gap-1.5">
          <span aria-hidden className={i.shape === "line" ? "h-0 w-4 border-t-2 border-dashed" : "h-2.5 w-2.5 rounded-[3px]"} style={i.shape === "line" ? { borderColor: i.color } : { background: i.color }} />
          {i.label}
        </li>
      ))}
    </ul>
  );
}
