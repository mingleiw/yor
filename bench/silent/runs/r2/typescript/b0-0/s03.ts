function floorDiv(a: bigint, b: bigint): bigint {
  let q = a / b;
  if (a % b !== 0n && ((a < 0n) !== (b < 0n))) q -= 1n;
  return q;
}
export function bucket_counts(a: bigint[], origin: bigint, width: bigint, nb: bigint): bigint[] {
  const m = Number(nb);
  const out: bigint[] = new Array(m + 2).fill(0n);
  for (const v of a) {
    const q = floorDiv(v - origin, width);
    if (q < 0n) out[0] += 1n;
    else if (q >= nb) out[m + 1] += 1n;
    else out[Number(q) + 1] += 1n;
  }
  return out;
}
