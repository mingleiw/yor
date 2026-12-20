const I64_MIN = -9223372036854775808n;
const I64_MAX = 9223372036854775807n;

function checkI64(x: unknown, name: string): bigint {
  if (typeof x !== "bigint") throw new Error(name + " must be bigint");
  if (x < I64_MIN || x > I64_MAX) throw new Error(name + " out of 64-bit range");
  return x;
}

function floorDiv(n: bigint, d: bigint): bigint {
  const q = n / d;
  if ((n % d !== 0n) && ((n < 0n) !== (d < 0n))) return q - 1n;
  return q;
}

export function max_window(a: bigint[], k: bigint): bigint[] {
  if (!Array.isArray(a)) throw new Error("a must be an array");
  checkI64(k, "k");
  const n = a.length;
  if (n > 2000) throw new Error("len(a) must be <= 2000");
  if (k < 1n || k > BigInt(n)) throw new Error("k must satisfy 1 <= k <= len(a)");
  for (const v of a) checkI64(v, "a[i]");
  const ki = Number(k);
  let s = 0n;
  for (let i = 0; i < ki; i++) s += a[i];
  if (s < I64_MIN || s > I64_MAX) throw new Error("window sum out of 64-bit range");
  let best = s;
  let start = 0;
  for (let i = 1; i + ki <= n; i++) {
    s += a[i + ki - 1] - a[i - 1];
    if (s < I64_MIN || s > I64_MAX) throw new Error("window sum out of 64-bit range");
    if (s > best) { best = s; start = i; }
  }
  return [best, BigInt(start), floorDiv(best, k)];
}
