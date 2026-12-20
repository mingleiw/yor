declare const console: { log: (...a: unknown[]) => void };
import { parse_bounded } from "./s01";
import { count_in_range } from "./s02";
import { bucket_counts } from "./s03";
import { max_window } from "./s04";
let fails = 0;
function eq(name: string, got: unknown, exp: unknown) {
  const g = JSON.stringify(got, (_k, v) => typeof v === "bigint" ? v.toString() : v);
  const e = JSON.stringify(exp, (_k, v) => typeof v === "bigint" ? v.toString() : v);
  if (g !== e) { fails++; console.log("FAIL", name, g, e); }
}
const s = (x: string) => [...x].map(c => BigInt(c.charCodeAt(0)));
const MAL = -9223372036854775808n, OOR = 9223372036854775807n;
eq("p1", parse_bounded(s("0000000000000000000000000000000000000007")), 7n);
eq("p2", parse_bounded(s("-0")), 0n);
eq("p3", parse_bounded(s("+0")), 0n);
eq("p4", parse_bounded(s("+")), MAL);
eq("p5", parse_bounded(s("-")), MAL);
eq("p6", parse_bounded(s("1000000000000000000")), 1000000000000000000n);
eq("p7", parse_bounded(s("-1000000000000000000")), -1000000000000000000n);
eq("p8", parse_bounded(s("1000000000000000001")), OOR);
eq("p9", parse_bounded(s("-1000000000000000001")), OOR);
eq("p10", parse_bounded(s(" 1")), MAL);
eq("p11", parse_bounded(s("1 ")), MAL);
eq("p12", parse_bounded(s("+-1")), MAL);
eq("p13", parse_bounded(s("99999999999999999999999999999999999999x")), MAL);
eq("p14", parse_bounded(s("9999999999999999999999999999999999999999")), OOR);
eq("p15", parse_bounded(s("1e5")), MAL);
eq("p16", parse_bounded(s("-00001000000000000000000")), OOR);
eq("p17", parse_bounded(s("1_0")), MAL);
eq("c1", count_in_range([1n,2n,2n,3n], 2n, 2n), 2n);
eq("c2", count_in_range([1n,2n,2n,3n], 0n, 1n), 1n);
eq("c3", count_in_range([1n,2n,2n,3n], 4n, 9n), 0n);
eq("c4", count_in_range([], MAL, OOR), 0n);
eq("c5", count_in_range([MAL, 0n, OOR], MAL, OOR), 3n);
eq("c6", count_in_range([MAL, 0n, OOR], OOR, OOR), 1n);
eq("b1", bucket_counts([], 0n, 1n, 2n), [0n,0n,0n,0n]);
eq("b2", bucket_counts([-1n, 0n, 9n, 10n, 19n, 20n], 0n, 10n, 2n), [1n,2n,2n,1n]);
eq("b3", bucket_counts([MAL, OOR], OOR, 1n, 1n), [1n,1n,0n]);
eq("b4", bucket_counts([MAL, OOR], MAL, OOR, 64n).reduce((x,y)=>x+y,0n), 2n);
eq("b5", bucket_counts([4n], 5n, 3n, 1n), [1n,0n,0n]);
eq("w1", max_window([OOR, -OOR, OOR], 2n), [0n,0n,0n]);
eq("w2", max_window([-7n], 1n), [-7n,0n,-7n]);
eq("w3", max_window([-3n,-4n], 2n), [-7n,0n,-4n]);
eq("w4", max_window([1n,3n,2n,2n,0n], 2n), [5n,1n,2n]);
eq("w5", max_window([5n,0n,5n], 1n), [5n,0n,5n]);
// random cross-check of max_window and bucket_counts vs brute
function rnd(n: number) { return BigInt(Math.floor(Math.random()*n) - Math.floor(n/2)); }
for (let t = 0; t < 2000; t++) {
  const n = 1 + Math.floor(Math.random()*8); const a = Array.from({length:n}, () => rnd(11));
  const k = 1 + Math.floor(Math.random()*n);
  let best: bigint | null = null, st = 0;
  for (let i = 0; i + k <= n; i++) { let x = 0n; for (let j = i; j < i+k; j++) x += a[j]; if (best === null || x > best) { best = x; st = i; } }
  const m = Math.floor(Number(best!)/k);
  eq("rw"+t, max_window(a, BigInt(k)), [best!, BigInt(st), BigInt(m)]);
  const origin = rnd(11), width = BigInt(1+Math.floor(Math.random()*4)), nb = 1+Math.floor(Math.random()*4);
  const out = new Array(nb+2).fill(0n);
  for (const v of a) { const q = Math.floor(Number(v-origin)/Number(width)); if (q<0) out[0]++; else if (q>=nb) out[nb+1]++; else out[q+1]++; }
  eq("rb"+t, bucket_counts(a, origin, width, BigInt(nb)), out.map((x:bigint)=>x));
  const lo = rnd(11), hi = lo + BigInt(Math.floor(Math.random()*5)); const sa = [...a].sort((x,y)=> x<y?-1:x>y?1:0);
  eq("rc"+t, count_in_range(sa, lo, hi), BigInt(sa.filter(v=>lo<=v&&v<=hi).length));
}
console.log("fails", fails);
