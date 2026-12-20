const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;

function reqI64(v: unknown, name: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${name} must be a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${name} out of signed 64-bit range`);
  return v;
}

export function count_close_pairs(a: bigint[], d: bigint): bigint {
  if (!Array.isArray(a)) throw new Error("a must be an array");
  reqI64(d, "d");
  if (d < 0n) throw new Error("d must be >= 0");
  if (a.length > 5000) throw new Error("a too long");
  for (let i = 0; i < a.length; i++) {
    reqI64(a[i], "a element");
    if (i > 0 && a[i - 1] > a[i]) throw new Error("a is not non-decreasing");
  }
  let count = 0n;
  let lo = 0;
  for (let j = 0; j < a.length; j++) {
    while (a[j] - a[lo] > d) lo++;
    count += BigInt(j - lo);
  }
  return count;
}
