// npm test: checks the site's statistics against values computed by the Python pipeline.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { nPerArm, normInv, detectableEffect, wilson } from "../src/lib/math.ts";

const data = JSON.parse(readFileSync(new URL("../src/data/site-data.json", import.meta.url)));
let passed = 0;
const check = (name, fn) => { fn(); passed++; console.log("  ok ", name); };

check("normInv matches scipy", () => {
  assert.ok(Math.abs(normInv(0.975) - 1.959963985) < 1e-6);
  assert.ok(Math.abs(normInv(0.8) - 0.841621234) < 1e-6);
});
check("sample size: brief inputs give 6,136 per arm (scipy)", () => assert.equal(nPerArm(0.204, 0.02), 6136));
check("sample size equals the exported pipeline value", () => assert.equal(nPerArm(0.204, 0.02), data.experiment.nPerArm));
check("sample size: 27.7% baseline gives 7,680 (scipy)", () => assert.equal(nPerArm(0.277, 0.02), 7680));
check("detectable effect with the eligible base is about 3.7 pts", () => {
  const d = detectableEffect(Math.floor(data.experiment.eligible / 2), 0.204);
  assert.ok(d > 0.036 && d < 0.038, String(d));
});
check("wilson interval brackets the rate", () => { const [l, h] = wilson(184, 266); assert.ok(l < 184 / 266 && h > 184 / 266); });
check("cube holds all 10,000 customers and 2,037 churners", () => {
  const n = data.cube.reduce((s, r) => s + r[9], 0), k = data.cube.reduce((s, r) => s + r[10], 0);
  assert.equal(n, data.kpis.customers); assert.equal(k, data.kpis.churned); assert.equal(n, 10000);
});
check("segments add up to the whole bank", () => {
  assert.equal(data.segments.reduce((s, x) => s + x.customers, 0), 10000);
  assert.equal(data.segments.reduce((s, x) => s + x.lostRevenue, 0), data.kpis.lostRevenue);
});
check("one-product churn from the cube matches the pipeline (27.7%)", () => {
  let n = 0, k = 0; for (const r of data.cube) if (r[3] === 0) { n += r[9]; k += r[10]; }
  assert.ok(Math.abs(k / n - data.experiment.singleProductChurn) < 1e-4);
});
console.log(`\n${passed} checks passed`);
