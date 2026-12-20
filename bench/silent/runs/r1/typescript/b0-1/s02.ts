const I64_MIN = -9223372036854775808n;
const I64_MAX = 9223372036854775807n;

function checkI64(x: unknown, name: string): bigint {
  if (typeof x !== "bigint") throw new Error(name + " must be bigint");
  if (x < I64_MIN || x > I64_MAX) throw new Error(name + " out of 64-bit range");
  return x;
}

export function count_in_range(a: bigint[], lo: bigint, hi: bigint): bigint {
  if (!Array.isArray(a)) throw new Error("a must be an array");
  if (a.length > 1000) throw new Error("len(a) must be <= 1000");
  checkI64(lo, "lo");
  checkI64(hi, "hi");
  if (lo > hi) throw new Error("lo must be <= hi");
  for (let i = 0; i < a.length; i++) {
    checkI64(a[i], "a[i]");
    if (i > 0 && a[i - 1] > a[i]) throw new Error("a must be sorted nondecreasing");
  }
  let n = 0n;
  for (const v of a) if (lo <= v && v <= hi) n++;
  return n;
}
