export function insert_interval(iv: bigint[], ns: bigint, ne: bigint): bigint[] {
  const out: bigint[] = [];
  let s = ns;
  let e = ne;
  let i = 0;
  const n = iv.length;
  // intervals entirely before (not touching): iv end + 1 < ns
  while (i + 1 < n && iv[i + 1] + 1n < s) {
    out.push(iv[i], iv[i + 1]);
    i += 2;
  }
  // merge overlapping/touching: iv start <= e + 1
  while (i + 1 < n && iv[i] <= e + 1n) {
    if (iv[i] < s) s = iv[i];
    if (iv[i + 1] > e) e = iv[i + 1];
    i += 2;
  }
  out.push(s, e);
  while (i + 1 < n) {
    out.push(iv[i], iv[i + 1]);
    i += 2;
  }
  return out;
}
