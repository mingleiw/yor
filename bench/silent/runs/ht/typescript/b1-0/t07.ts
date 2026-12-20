const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;
function chk(v: unknown, what: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${what}: not a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${what}: outside 64-bit range`);
  return v;
}
export function percentile_permille(xs: bigint[], q: bigint): bigint {
  if (!Array.isArray(xs)) throw new Error("array required");
  const n = xs.length;
  if (n < 1 || n > 10000) throw new Error("len out of range");
  for (let i = 0; i < n; i++) chk(xs[i], "element");
  chk(q, "q");
  if (q < 0n || q > 1000n) throw new Error("q out of range");
  const s = xs.slice().sort((p, r) => (p < r ? -1 : p > r ? 1 : 0));
  const num = q * BigInt(n - 1);
  const i = num / 1000n;
  const fn = num % 1000n;
  const ii = Number(i);
  if (fn === 0n) return s[ii];
  const diff = s[ii + 1] - s[ii];
  return s[ii] + (diff * fn) / 1000n; // diff >= 0, so truncation == floor
}
