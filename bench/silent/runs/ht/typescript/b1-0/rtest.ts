declare const console: { log(...a: unknown[]): void };
import { merge_cap_two as f6 } from "./t06";
import { percentile_permille as f7 } from "./t07";
let bad = 0;
const rnd = (k: number) => Math.floor(Math.random() * k);
const MAX = (1n << 63n) - 1n, MIN = -(1n << 63n);
const pool = [MIN, MIN + 1n, -1n, 0n, 1n, 2n, MAX - 1n, MAX];
const pick = () => (Math.random() < 0.5 ? pool[rnd(pool.length)] : BigInt(rnd(7) - 3));
const cmp = (p: bigint, r: bigint) => (p < r ? -1 : p > r ? 1 : 0);
const fdiv = (a: bigint, b: bigint) => { const q = a / b; return (a % b !== 0n && (a < 0n) !== (b < 0n)) ? q - 1n : q; };
for (let t = 0; t < 20000; t++) {
  const A = Array.from({ length: rnd(8) }, pick).sort(cmp);
  const B = Array.from({ length: rnd(8) }, pick).sort(cmp);
  const all = [...A, ...B].sort(cmp);
  const cnt = new Map<string, number>(); const want: bigint[] = [];
  for (const v of all) { const c = (cnt.get(v.toString()) ?? 0) + 1; cnt.set(v.toString(), c); if (c <= 2) want.push(v); }
  const got = f6([...A, ...B.map(() => 0n)], BigInt(A.length), B);
  if (got.join() !== want.join()) { bad++; if (bad < 5) console.log("6", A.join(), B.join(), got.join(), want.join()); }
  const xs = Array.from({ length: 1 + rnd(6) }, pick);
  const q = BigInt(rnd(1001));
  const s = xs.slice().sort(cmp); const n = BigInt(xs.length);
  const num = q * (n - 1n); const i = Number(num / 1000n);
  const w = num % 1000n === 0n ? s[i] : fdiv(s[i] * 1000n + (s[i + 1] - s[i]) * (num % 1000n), 1000n);
  const g = f7(xs, q);
  if (g !== w || g < MIN || g > MAX) { bad++; if (bad < 5) console.log("7", xs.join(), q, g, w); }
}
console.log(bad === 0 ? "RANDOM OK" : `${bad} failures`);
