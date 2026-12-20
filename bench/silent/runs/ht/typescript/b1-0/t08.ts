const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;
function chk(v: unknown, what: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${what}: not a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${what}: outside 64-bit range`);
  return v;
}
export function digits_floor_mod(d: bigint[], base: bigint, neg: boolean, m: bigint): bigint {
  if (!Array.isArray(d)) throw new Error("array required");
  if (typeof neg !== "boolean") throw new Error("neg must be boolean");
  chk(base, "base");
  chk(m, "m");
  if (base < 2n || base > 36n) throw new Error("base out of range");
  if (m < 1n) throw new Error("m < 1");
  if (d.length > 2000) throw new Error("too many digits");
  for (let i = 0; i < d.length; i++) {
    const x = chk(d[i], "digit");
    if (x < 0n || x >= base) throw new Error("digit out of range");
  }
  let r = 0n;
  for (let i = 0; i < d.length; i++) r = (r * base + d[i]) % m;
  if (neg) r = (m - r) % m;
  return r;
}
