const I64_MIN = -9223372036854775808n;
const I64_MAX = 9223372036854775807n;

function checkI64(x: unknown, name: string): bigint {
  if (typeof x !== "bigint") throw new Error(name + " must be bigint");
  if (x < I64_MIN || x > I64_MAX) throw new Error(name + " out of 64-bit range");
  return x;
}

function floorDiv(a: bigint, b: bigint): bigint {
  const q = a / b;
  if (a % b !== 0n && (a < 0n) !== (b < 0n)) return q - 1n;
  return q;
}

export function bucket_counts(a: bigint[], origin: bigint, width: bigint, nb: bigint): bigint[] {
  if (!Array.isArray(a)) throw new Error("a must be an array");
  if (a.length > 1000) throw new Error("a too long");
  checkI64(origin, "origin");
  checkI64(width, "width");
  checkI64(nb, "nb");
  if (width < 1n) throw new Error("width must be >= 1");
  if (nb < 1n || nb > 64n) throw new Error("nb out of range");
  for (const v of a) checkI64(v, "a[i]");
  const n = Number(nb);
  const out: bigint[] = new Array<bigint>(n + 2).fill(0n);
  for (const v of a) {
    const q = floorDiv(v - origin, width);
    if (q < 0n) out[0]++;
    else if (q >= nb) out[n + 1]++;
    else out[Number(q) + 1]++;
  }
  return out;
}
