export function count_in_range(a: bigint[], lo: bigint, hi: bigint): bigint {
  let c = 0n;
  for (const v of a) {
    if (lo <= v && v <= hi) c += 1n;
  }
  return c;
}
