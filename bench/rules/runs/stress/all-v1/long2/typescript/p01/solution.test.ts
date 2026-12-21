import { transfer, apply_batch, richest } from "./solution";

// No @types/node available offline; declare the two globals the test uses.
declare const console: { log(...args: unknown[]): void };
declare const process: { exit(code: number): never };
const origLog = console.log.bind(console);

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) {
    failures++;
    origLog(`FAIL ${name}: got ${g} want ${w}`);
  }
}
function throws(name: string, f: () => unknown): void {
  try {
    f();
    failures++;
    origLog(`FAIL ${name}: did not throw`);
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

// apply_batch fee + refusal logging (capture console.log)
const realLog = console.log;
let logged: string[] = [];
console.log = (...a: unknown[]) => { logged.push(a.join(" ")); };
function batchLog(b: bigint[], o: bigint[]): [bigint[], string[]] {
  logged = [];
  const r = apply_batch(b, o);
  return [r, logged];
}
eq("fee ex", batchLog([10n, 5n, 0n], [1n, 2n, 4n, 2n, 1n, 7n]), [[11n, 0n, 4n], ["REFUSED 2 1 7"]]);
eq("spec ex logs", batchLog([5n, 0n], [0n, 1n, 3n, 0n, 1n, 9n, 1n, 0n]), [[2n, 3n], ["REFUSED 0 1 9"]]);
eq("fee exact", batchLog([0n, 3n, 0n], [1n, 2n, 3n, 1n, 2n, 2n]), [[1n, 0n, 2n], ["REFUSED 1 2 3"]]);
eq("to house no fee", batchLog([0n, 3n], [1n, 0n, 3n]), [[3n, 0n], []]);
eq("from house no fee", batchLog([3n, 0n], [0n, 1n, 3n]), [[0n, 3n], []]);
eq("junk logged", batchLog([5n, 5n], [-1n, 0n, 1n, 0n, 0n, 1n, 0n, 1n, 0n, 9n]), [[5n, 5n], ["REFUSED -1 0 1", "REFUSED 0 0 1", "REFUSED 0 1 0"]]);
eq("neg start logged", batchLog([5n, -1n], [0n, 1n, 1n]), [[5n, -1n], ["REFUSED 0 1 1"]]);
const fo = [1n, 5n, 0n];
apply_batch(fo, [1n, 2n, 2n]);
eq("fee no mutate", fo, [1n, 5n, 0n]);
logged = [];
transfer([5n, 0n], 0n, 1n, 3n);
try { transfer([5n, 0n], 0n, 1n, 9n); } catch { /* expected */ }
eq("transfer silent", logged, []);
eq("transfer no fee", transfer([5n, 5n, 0n], 1n, 2n, 5n), [5n, 0n, 5n]);

// apply_batch robustness
const big = 9223372036854775807n;
const small = -9223372036854775808n;
eq("batch empty", apply_batch([1n], []), [1n]);
eq("batch junk", apply_batch([5n, 5n], [big, small, big, small, 0n, 1n, 0n, 1n, small, 1n, 0n, big]), [5n, 5n]);
// house account 0 pays no fee; 1 -> 2 needs 5 + 1 but has 5, so it and 2 -> 0 are refused
eq("batch chain", apply_batch([5n, 0n, 0n], [0n, 1n, 5n, 1n, 2n, 5n, 2n, 0n, 1n]), [0n, 5n, 0n]);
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
if (dt > 2000) { failures++; origLog(`FAIL perf ${dt}ms`); }
eq("perf sum", res.reduce((a, b) => a + b, 0n), BigInt(n) * 10n);

console.log = realLog;
console.log(failures === 0 ? "ALL PASS" : `${failures} FAILURES`);
if (failures) process.exit(1);
