const I64_MIN = -9223372036854775808n;
const I64_MAX = 9223372036854775807n;

function checkI64(v: unknown, name: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${name} must be a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${name} out of 64-bit range`);
  return v;
}

function floorDiv2(x: bigint): bigint {
  const q = x / 2n;
  return x < 0n && q * 2n !== x ? q - 1n : q;
}

export function distinct_midpoint(a: bigint[], k: bigint): bigint {
  if (!Array.isArray(a)) throw new Error("a must be an array");
  checkI64(k, "k");
  if (a.length > 2000) throw new Error("len(a) must be <= 2000");
  for (let i = 0; i < a.length; i++) checkI64(a[i], `a[${i}]`);
  if (k < 0n) throw new Error("k must be >= 0");
  const d = Array.from(new Set<bigint>(a)).sort((p, q) => (p < q ? -1 : p > q ? 1 : 0));
  if (k + 2n > BigInt(d.length)) throw new Error("k + 2 must be <= number of distinct values");
  const ki = Number(k);
  return floorDiv2(d[ki] + d[ki + 1]);
}
