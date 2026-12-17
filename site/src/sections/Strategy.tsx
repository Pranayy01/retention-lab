import { useMemo, useState } from "react";
import { ice, interventions, metrics } from "../content";
import { Badge, Card, Section, Segmented } from "../components/ui";

export function Strategy() {
  const [sort, setSort] = useState<"ice" | "impact" | "confidence" | "ease">("ice");
  const rows = useMemo(() => [...interventions].sort((a, b) => (sort === "ice" ? ice(b) - ice(a) : b[sort] - a[sort])), [sort]);
  const [open, setOpen] = useState<string | null>(rows[0].id);

  return (
    <Section id="strategy" eyebrow="F · Product strategy" title="From patterns to product bets"
      lede={<p>Each idea is written as a product bet: the problem, who it is for, the change in behaviour it is meant to cause, and how we would know. The ICE scores (impact, confidence, ease; 1 to 5 each) are <b>analyst judgement</b>, not outputs of the data. The reason for each score is shown so you can disagree with it.</p>}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-ink-3">Sort by</p>
        <Segmented label="Sort ideas by" value={sort} onChange={setSort}
          options={[{ value: "ice", label: "ICE score" }, { value: "impact", label: "Impact" }, { value: "confidence", label: "Confidence" }, { value: "ease", label: "Ease" }]} />
      </div>

      <ol className="space-y-3">
        {rows.map((r, idx) => {
          const isOpen = open === r.id;
          return (
            <li key={r.id} className="rounded-xl border border-line bg-white">
              <button onClick={() => setOpen(isOpen ? null : r.id)} aria-expanded={isOpen} aria-controls={`bet-${r.id}`}
                className="flex w-full flex-wrap items-center gap-x-4 gap-y-2 px-5 py-4 text-left focus-visible:outline-2 focus-visible:outline-navy">
                <span className="tabular flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-navy-soft text-sm font-semibold text-navy">{idx + 1}</span>
                <span className="min-w-0 flex-1">
                  <span className="block font-semibold leading-snug text-ink">{r.title}</span>
                  <span className="mt-1 flex flex-wrap gap-1.5">
                    <Badge tone={r.kind === "Foundation" ? "navy" : "neutral"}>{r.kind}</Badge>
                    <Badge>{r.segment === "All" ? "All customers" : `Segment ${r.segment}`}</Badge>
                    <Badge tone={r.complexity === "Low" ? "good" : r.complexity === "High" ? "risk" : "warn"}>{r.complexity} complexity</Badge>
                  </span>
                </span>
                <span className="tabular flex items-center gap-3 text-sm text-ink-3">
                  <span title="Impact">I {r.impact}</span><span title="Confidence">C {r.confidence}</span><span title="Ease">E {r.ease}</span>
                  <span className="rounded-md bg-navy px-2 py-1 text-sm font-semibold text-white" title="Impact × Confidence × Ease">{ice(r)}</span>
                  <svg aria-hidden className={`h-4 w-4 transition-transform ${isOpen ? "rotate-180" : ""}`} viewBox="0 0 20 20" fill="currentColor"><path d="M5.3 7.3a1 1 0 011.4 0L10 10.6l3.3-3.3a1 1 0 111.4 1.4l-4 4a1 1 0 01-1.4 0l-4-4a1 1 0 010-1.4z" /></svg>
                </span>
              </button>
              {isOpen && (
                <div id={`bet-${r.id}`} className="grid gap-x-8 gap-y-4 border-t border-line px-5 py-5 text-sm leading-relaxed md:grid-cols-2">
                  {[["Problem", r.problem], ["Solution", r.solution], ["Behaviour we want", r.behaviour], ["Success metric", r.success], ["Guardrail", r.guardrail]].map(([h, t]) => (
                    <div key={h}><p className="text-[0.75rem] font-semibold uppercase tracking-wide text-ink-3">{h}</p><p className="mt-1 text-ink-2">{t}</p></div>
                  ))}
                  <div className="md:col-span-2 rounded-lg bg-canvas p-4">
                    <p className="text-[0.75rem] font-semibold uppercase tracking-wide text-ink-3">Why these scores</p>
                    <ul className="mt-2 space-y-1.5 text-ink-2">
                      <li><b className="text-ink">Impact {r.impact}.</b> {r.why.impact}</li>
                      <li><b className="text-ink">Confidence {r.confidence}.</b> {r.why.confidence}</li>
                      <li><b className="text-ink">Ease {r.ease}.</b> {r.why.ease}</li>
                    </ul>
                  </div>
                </div>
              )}
            </li>
          );
        })}
      </ol>

      <h3 className="mt-14 text-lg font-semibold text-ink">Three early-warning metrics</h3>
      <p className="mt-2 max-w-3xl text-ink-2">"Exited" only tells the bank that a customer has already gone. These measures move earlier. None can be calculated from the current data: each needs data the bank would have to start collecting.</p>
      <div className="mt-5 grid gap-4 md:grid-cols-3">
        {metrics.map((m) => (
          <Card key={m.name} title={m.name} sub={`Warns of ${m.warns}`}>
            <div className="space-y-3 text-sm leading-relaxed text-ink-2">
              <p><span className="font-semibold text-ink">Definition. </span>{m.formula}</p>
              <p><span className="font-semibold text-ink">Why it should work. </span>{m.why}</p>
              <p><span className="font-semibold text-ink">To build it. </span>{m.build}</p>
            </div>
          </Card>
        ))}
      </div>
    </Section>
  );
}
