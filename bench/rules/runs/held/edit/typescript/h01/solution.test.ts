import { admit, peak } from "./solution";
declare const console: { log: (...a: unknown[]) => void };

function eq(a: unknown, b: unknown, msg: string): void {
  const sa = JSON.stringify(a, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const sb = JSON.stringify(b, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (sa !== sb) throw new Error(`${msg}: got ${sa}, want ${sb}`);
}
function throws(f: () => unknown, msg: string): void {
  try { f(); } catch { return; }
  throw new Error(`${msg}: expected throw`);
}
// brute force reference for the new admit rule
function admitRef(times: bigint[], window: bigint, limit: bigint): bigint[] {
  return times.map((t, i) => {
    let c = 0n;
    for (let j = 0; j < i; j++) if (times[j] > t - window && times[j] <= t) c++;
    return c < limit ? 1n : 0n;
  });
}

eq(admit([0n, 1n, 2n, 3n], 3n, 2n), [1n, 1n, 0n, 0n], "change example");
eq(admit([5n, 5n, 5n], 10n, 2n), [1n, 1n, 0n], "equal times");
eq(admit([], 3n, 1n), [], "empty");
eq(peak([0n, 1n, 2n, 3n], 3n), 3n, "peak1");
eq(peak([0n, 10n, 20n], 5n), 1n, "peak2");
eq(peak([], 7n), 0n, "peak3");
throws(() => admit([1n, 0n], 3n, 1n), "out of order admit");
throws(() => peak([1n, 0n], 3n), "out of order peak");
throws(() => admit([-1n], 3n, 1n), "negative");
throws(() => admit([0n], 0n, 1n), "window");
throws(() => admit([0n], 1n, 0n), "limit");
const input = [0n, 1n, 2n];
admit(input, 2n, 1n); peak(input, 2n);
eq(input, [0n, 1n, 2n], "input unchanged");
let seed = 7;
const rnd = (n: number) => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed % n; };
for (let k = 0; k < 2000; k++) {
  const n = rnd(12); const ts: bigint[] = []; let cur = 0;
  for (let i = 0; i < n; i++) { cur += rnd(4); ts.push(BigInt(cur)); }
  const w = BigInt(1 + rnd(6)), lim = BigInt(1 + rnd(4));
  eq(admit(ts, w, lim), admitRef(ts, w, lim), `random ${ts} w=${w} l=${lim}`);
}
const big: bigint[] = []; for (let i = 0; i < 1000000; i++) big.push(BigInt(i >> 2));
const t0 = Date.now(); admit(big, 50n, 10n); peak(big, 50n);
console.log("all tests passed; 1M run ms:", Date.now() - t0);
