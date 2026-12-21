import { transfer, apply_batch, richest } from "./solution";

// No @types/node available offline; declare the two globals the test uses.
declare const console: { log(...args: unknown[]): void };
declare const process: { exit(code: number): never };

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) {
    failures++;
    console.log(`FAIL ${name}: got ${g} want ${w}`);
  }
}
function throws(name: string, f: () => unknown): void {
  try {
    f();
    failures++;
    console.log(`FAIL ${name}: did not throw`);
  } catch {
    /* expected */
  }
}

// Spec examples
eq("transfer ex", transfer([5n, 0n], 0n, 1n, 3n), [2n, 3n]);
eq("batch ex", apply_batch([5n, 0n], [0n, 1n, 3n, 0n, 1n, 9n, 1n, 0n]), [2n, 3n]);
eq("richest ex", richest([3n, 7n, 7n]), 1n);

// transfer refusals
throws("src oob", () => transfer([5n, 0n], 2n, 1n, 1n));
throws("src neg", () => transfer([5n, 0n], -1n, 1n, 1n));
throws("dst oob", () => transfer([5n, 0n], 0n, 2n, 1n));
throws("same", () => transfer([5n, 0n], 0n, 0n, 1n));
throws("zero amt", () => transfer([5n, 0n], 0n, 1n, 0n));
throws("neg amt", () => transfer([5n, 0n], 0n, 1n, -1n));
throws("too much", () => transfer([5n, 0n], 0n, 1n, 6n));
throws("neg balance", () => transfer([5n, -1n], 0n, 1n, 1n));
eq("all", transfer([5n, 0n], 0n, 1n, 5n), [0n, 5n]);

// no mutation
const orig = [5n, 0n];
transfer(orig, 0n, 1n, 2n);
apply_batch(orig, [0n, 1n, 2n]);
eq("no mutate", orig, [5n, 0n]);

// apply_batch robustness
const big = 9223372036854775807n;
const small = -9223372036854775808n;
eq("batch empty", apply_batch([1n], []), [1n]);
eq("batch junk", apply_batch([5n, 5n], [big, small, big, small, 0n, 1n, 0n, 1n, small, 1n, 0n, big]), [5n, 5n]);
eq("batch chain", apply_batch([5n, 0n, 0n], [0n, 1n, 5n, 1n, 2n, 5n, 2n, 0n, 1n]), [1n, 0n, 4n]);
eq("batch neg start", apply_batch([5n, -1n], [0n, 1n, 1n]), [5n, -1n]);

// richest
eq("richest single", richest([0n]), 0n);
eq("richest first", richest([9n, 1n, 9n]), 0n);

// performance: large batch must be linear
const n = 200000;
const bal: bigint[] = new Array(n).fill(10n);
const ops: bigint[] = [];
for (let i = 0; i < 300000; i++) ops.push(BigInt(i % n), BigInt((i + 1) % n), 1n);
const t0 = Date.now();
const res = apply_batch(bal, ops);
const dt = Date.now() - t0;
if (dt > 2000) { failures++; console.log(`FAIL perf ${dt}ms`); }
eq("perf sum", res.reduce((a, b) => a + b, 0n), BigInt(n) * 10n);

console.log(failures === 0 ? "ALL PASS" : `${failures} FAILURES`);
if (failures) process.exit(1);
