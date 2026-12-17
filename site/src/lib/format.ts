export const pct = (v: number, d = 1) => (Number.isFinite(v) ? `${(v * 100).toFixed(d)}%` : "–");
export const pts = (v: number, d = 1) => `${(v * 100).toFixed(d)} pts`;
export const int = (v: number) => (Number.isFinite(v) ? Math.round(v).toLocaleString("en-GB") : "–");
export const eur = (v: number) => {
  if (!Number.isFinite(v)) return "–";
  const a = Math.abs(v);
  if (a >= 1e6) return `€${(v / 1e6).toFixed(2)}m`;
  if (a >= 1e3) return `€${Math.round(v / 1e3).toLocaleString("en-GB")}k`;
  return `€${Math.round(v)}`;
};
export const times = (v: number, d = 1) => `${v.toFixed(d)}×`;
