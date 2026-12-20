function floorDiv2(v: bigint): bigint {
  const q = v / 2n;
  if (v % 2n !== 0n && v < 0n) return q - 1n;
  return q;
}

export function distinct_midpoint(a: bigint[], k: bigint): bigint {
  const d = Array.from(new Set<bigint>(a)).sort((p, q) => (p < q ? -1 : p > q ? 1 : 0));
  const ki = Number(k);
  return floorDiv2(d[ki] + d[ki + 1]);
}
