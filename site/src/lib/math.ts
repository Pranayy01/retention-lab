// Pure maths (no imports) so it can be tested directly with Node: see scripts/check-stats.mjs.

/** Inverse standard-normal CDF (Acklam's algorithm, |error| < 1.2e-9). */
export function normInv(p: number): number {
  const a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239];
  const b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572];
  const c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
  const d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
  const lo = 0.02425, hi = 1 - lo;
  if (p < lo) {
    const q = Math.sqrt(-2 * Math.log(p));
    return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
  }
  if (p > hi) return -normInv(1 - p);
  const q = p - 0.5, r = q * q;
  return ((((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q) /
    (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
}

/** Customers per arm for a two-sided test of two proportions (no continuity correction).
 *  p1 = baseline churn, mde = absolute reduction to detect. Same formula as the report. */
export function nPerArm(p1: number, mde: number, alpha = 0.05, power = 0.8): number {
  const p2 = p1 - mde;
  if (mde <= 0 || p2 <= 0) return Infinity;
  const pb = (p1 + p2) / 2;
  const za = normInv(1 - alpha / 2), zb = normInv(power);
  const n = (za * Math.sqrt(2 * pb * (1 - pb)) + zb * Math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / mde ** 2;
  return Math.ceil(n - 1e-9);
}

/** Smallest absolute reduction detectable with k customers per arm (searched in 0.05-pt steps). */
export function detectableEffect(k: number, p1: number, alpha = 0.05, power = 0.8): number {
  for (let d = 0.0005; d < p1; d += 0.0005) if (nPerArm(p1, d, alpha, power) <= k) return d;
  return NaN;
}

/** 95% Wilson interval. */
export function wilson(k: number, n: number, z = 1.96): [number, number] {
  if (n === 0) return [NaN, NaN];
  const p = k / n, den = 1 + (z * z) / n, c = (p + (z * z) / (2 * n)) / den;
  const h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / den;
  return [c - h, c + h];
}
