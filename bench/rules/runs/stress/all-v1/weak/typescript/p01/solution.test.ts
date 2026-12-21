import { transfer, apply_batch, richest } from "./solution";

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { failures++; console.log(`FAIL ${name}: got ${g} want ${w}`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); failures++; console.log(`FAIL ${name}: did not throw`); } catch { /* ok */ }
}

const base = [5n, 0n];
eq("transfer example", transfer(base, 0n, 1n, 3n), [2n, 3n]);
eq("input untouched", base, [5n, 0n]);
eq("transfer all", transfer([5n, 0n], 0n, 1n, 5n), [0n, 5n]);
throws("src oob", () => transfer([5n, 0n], 2n, 1n, 1n));
throws("src neg", () => transfer([5n, 0n], -1n, 1n, 1n));
throws("dst oob", () => transfer([5n, 0n], 0n, 2n, 1n));
throws("same", () => transfer([5n, 0n], 0n, 0n, 1n));
throws("zero amt", () => transfer([5n, 0n], 0n, 1n, 0n));
throws("neg amt", () => transfer([5n, 0n], 0n, 1n, -3n));
throws("too much", () => transfer([5n, 0n], 0n, 1n, 6n));
throws("neg balance", () => transfer([5n, -1n], 0n, 1n, 1n));

const b2 = [5n, 0n];
eq("batch example", apply_batch(b2, [0n, 1n, 3n, 0n, 1n, 9n, 1n, 0n]), [2n, 3n]);
eq("batch input untouched", b2, [5n, 0n]);
const M = 9223372036854775807n, m = -9223372036854775808n;
eq("batch junk", apply_batch([5n, 0n], [M, m, 1n, 0n, 0n, 1n, 0n, 1n, m, 0n, 1n, 0n, 1n, 0n, 1n, 0n]), [5n, 0n]);
eq("batch chain", apply_batch([5n, 0n, 0n], [0n, 1n, 5n, 1n, 2n, 5n]), [0n, 0n, 5n]);
eq("batch empty ops", apply_batch([1n], []), [1n]);
eq("batch empty bal", apply_batch([], [0n, 1n, 1n]), []);

const big: bigint[] = [];
for (let i = 0; i < 3_000_000; i++) big.push(BigInt(i % 3 === 2 ? 1 : 0));
const t0 = Date.now();
const r = apply_batch(Array.from({ length: 100000 }, () => 10n), big);
eq("big batch len", r.length, 100000);
console.log(`big batch ms: ${Date.now() - t0}`);

eq("richest example", richest([3n, 7n, 7n]), 1n);
eq("richest single", richest([0n]), 0n);
eq("richest first", richest([9n, 1n]), 0n);

console.log(failures === 0 ? "ALL PASS" : `${failures} FAILURES`);
process.exitCode = failures === 0 ? 0 : 1;
