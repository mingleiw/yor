declare const console: { log(...a: unknown[]): void };
declare const process: { exit(code: number): never };
import { admit, peak } from "./solution";

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { failures++; console.log(`FAIL ${name}: got ${g} want ${w}`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); failures++; console.log(`FAIL ${name}: did not throw`); } catch { /* expected */ }
}
const b = (xs: number[]) => xs.map(BigInt);

// Brute-force references straight from the spec.
function admitRef(times: bigint[], w: bigint, limit: bigint): bigint[] {
  const out: bigint[] = [];
  for (let i = 0; i < times.length; i++) {
    let c = 0n;
    for (let j = 0; j < i; j++) if (out[j] === 1n && times[j] > times[i] - w && times[j] <= times[i]) c++;
    out.push(c < limit ? 1n : 0n);
  }
  return out;
}
function peakRef(times: bigint[], w: bigint): bigint {
  let best = 0n;
  for (const t of times) {
    let c = 0n;
    for (const s of times) if (s > t - w && s <= t) c++;
    if (c > best) best = c;
  }
  return best;
}

eq("ex1", admit(b([0, 1, 2, 3]), 3n, 2n), b([1, 1, 0, 1]));
eq("ex2", admit(b([5, 5, 5]), 10n, 2n), b([1, 1, 0]));
eq("ex3", peak(b([0, 1, 2, 3]), 3n), 3n);
eq("ex4", peak(b([0, 10, 20]), 5n), 1n);
eq("ex5", peak([], 7n), 0n);
eq("empty admit", admit([], 1n, 1n), []);

throws("admit unsorted", () => admit(b([2, 1]), 3n, 1n));
throws("admit negative", () => admit(b([-1, 1]), 3n, 1n));
throws("admit window0", () => admit(b([1]), 0n, 1n));
throws("admit limit0", () => admit(b([1]), 3n, 0n));
throws("peak unsorted", () => peak(b([2, 1]), 3n));
throws("peak negative", () => peak(b([-1]), 3n));
throws("peak window0", () => peak(b([1]), 0n));

const input = b([1, 2, 3]);
admit(input, 2n, 1n); peak(input, 2n);
eq("no mutation", input, b([1, 2, 3]));

let seed = 12345;
const rnd = (n: number) => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed % n; };
for (let k = 0; k < 3000; k++) {
  const n = rnd(12);
  const ts: bigint[] = [];
  let cur = rnd(5);
  for (let i = 0; i < n; i++) { cur += rnd(4); ts.push(BigInt(cur)); }
  const w = BigInt(1 + rnd(6)), lim = BigInt(1 + rnd(4));
  eq(`rand admit ${ts} w=${w} l=${lim}`, admit(ts, w, lim), admitRef(ts, w, lim));
  eq(`rand peak ${ts} w=${w}`, peak(ts, w), peakRef(ts, w));
}

const big: bigint[] = [];
for (let i = 0; i < 2_000_000; i++) big.push(BigInt(i >> 1));
const t0 = Date.now();
admit(big, 1000n, 50n); peak(big, 1000n);
console.log(`2M-element run took ${Date.now() - t0} ms`);

console.log(failures === 0 ? "ALL PASS" : `${failures} FAILURES`);
if (failures) process.exit(1);
