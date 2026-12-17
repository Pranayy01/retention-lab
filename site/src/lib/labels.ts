import { data, type DimName } from "./data";

export const DIM_LABEL: Record<DimName, string> = {
  geography: "Country", gender: "Gender", age: "Age band", products: "Products held", active: "Activity",
  balance: "Balance", tenure: "Tenure (years)", card: "Credit card", segment: "Segment",
};

const segShort: Record<string, string> = { S1: "Over-sold (3+)", S2: "Dormant 46+", S3: "Single-product", S4: "Two-product" };

/** Human label for a value of a dimension. */
export function valueLabel(dim: DimName, v: string): string {
  switch (dim) {
    case "active": return v === "1" ? "Active" : "Inactive";
    case "card": return v === "1" ? "Has card" : "No card";
    case "products": return v === "1" ? "1 product" : `${v} products`;
    case "segment": return segShort[v] ?? v;
    case "balance": return ({ Zero: "€0", "Under 50k": "< €50k", "50k-150k": "€50–150k", "150k+": "€150k+" } as Record<string, string>)[v] ?? v;
    case "age": return v.replace("-", "–");
    default: return v;
  }
}

/** Shorter label for axis ticks. */
export function tickLabel(dim: DimName, v: string): string {
  if (dim === "products") return v;
  if (dim === "tenure") return v;
  return valueLabel(dim, v);
}

export const dimValues = (dim: DimName) => data.dims[dim].map((v, i) => ({ i, v, label: valueLabel(dim, v) }));
