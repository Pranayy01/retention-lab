// Churn rates from the customer cube in site-data.json, with filters.
import { data, DIM_ORDER, type DimName } from "./data";
import { wilson } from "./math";

export { normInv, nPerArm, detectableEffect, wilson } from "./math";

export type Filters = Partial<Record<DimName, number[]>>; // allowed indices per dimension; missing/empty = all

/** Churn rate by one dimension, applying every filter except the one on that dimension. */
export function rateBy(dim: DimName, filters: Filters) {
  const di = DIM_ORDER.indexOf(dim);
  const labels = data.dims[dim];
  const n = new Array(labels.length).fill(0), k = new Array(labels.length).fill(0);
  for (const row of data.cube) {
    let keep = true;
    for (const [fd, allowed] of Object.entries(filters) as [DimName, number[]][]) {
      if (fd === dim || !allowed || allowed.length === 0) continue;
      if (!allowed.includes(row[DIM_ORDER.indexOf(fd)])) { keep = false; break; }
    }
    if (!keep) continue;
    n[row[di]] += row[9];
    k[row[di]] += row[10];
  }
  return labels.map((label, i) => ({ label, n: n[i], churned: k[i], rate: n[i] ? k[i] / n[i] : NaN, ci: wilson(k[i], n[i]) }));
}

/** Overall churn for the filtered population. */
export function overall(filters: Filters) {
  let n = 0, k = 0;
  for (const row of data.cube) {
    let keep = true;
    for (const [fd, allowed] of Object.entries(filters) as [DimName, number[]][]) {
      if (!allowed || allowed.length === 0) continue;
      if (!allowed.includes(row[DIM_ORDER.indexOf(fd)])) { keep = false; break; }
    }
    if (keep) { n += row[9]; k += row[10]; }
  }
  return { n, churned: k, rate: n ? k / n : NaN };
}

/** Two-way churn table (for the heatmap). */
export function crossTab(rowDim: DimName, colDim: DimName, filters: Filters) {
  const ri = DIM_ORDER.indexOf(rowDim), ci = DIM_ORDER.indexOf(colDim);
  const R = data.dims[rowDim].length, C = data.dims[colDim].length;
  const n = Array.from({ length: R }, () => new Array(C).fill(0));
  const k = Array.from({ length: R }, () => new Array(C).fill(0));
  for (const row of data.cube) {
    let keep = true;
    for (const [fd, allowed] of Object.entries(filters) as [DimName, number[]][]) {
      if (fd === rowDim || fd === colDim || !allowed || allowed.length === 0) continue;
      if (!allowed.includes(row[DIM_ORDER.indexOf(fd)])) { keep = false; break; }
    }
    if (!keep) continue;
    n[row[ri]][row[ci]] += row[9];
    k[row[ri]][row[ci]] += row[10];
  }
  return { n, k };
}
