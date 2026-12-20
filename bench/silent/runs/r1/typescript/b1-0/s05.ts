const I64_MIN = -9223372036854775808n;
const I64_MAX = 9223372036854775807n;

function checkI64(v: unknown, name: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${name} must be a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${name} out of 64-bit range`);
  return v;
}

export function insert_interval(iv: bigint[], ns: bigint, ne: bigint): bigint[] {
  if (!Array.isArray(iv)) throw new Error("iv must be an array");
  checkI64(ns, "ns");
  checkI64(ne, "ne");
  if (iv.length % 2 !== 0) throw new Error("len(iv) must be even");
  if (iv.length > 2000) throw new Error("len(iv) must be <= 2000");
  for (let i = 0; i < iv.length; i++) checkI64(iv[i], `iv[${i}]`);
  for (let j = 0; j < iv.length; j += 2) {
    if (iv[j] > iv[j + 1]) throw new Error(`interval ${j / 2} has start > end`);
    if (j + 2 < iv.length && !(iv[j + 1] + 1n < iv[j + 2])) {
      throw new Error(`intervals ${j / 2} and ${j / 2 + 1} not sorted/disjoint/non-touching`);
    }
  }
  if (ns > ne) throw new Error("ns must be <= ne");

  const out: bigint[] = [];
  let s = ns;
  let e = ne;
  let placed = false;
  for (let j = 0; j < iv.length; j += 2) {
    const a = iv[j];
    const b = iv[j + 1];
    if (b + 1n < s) {
      out.push(a, b); // entirely before, not touching
    } else if (e + 1n < a) {
      if (!placed) { out.push(s, e); placed = true; }
      out.push(a, b); // entirely after
    } else {
      // overlaps or touches: merge (exact bigint arithmetic)
      if (a < s) s = a;
      if (b > e) e = b;
    }
  }
  if (!placed) out.push(s, e);
  return out;
}
