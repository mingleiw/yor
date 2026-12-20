export function digits_floor_mod(d: bigint[], base: bigint, neg: boolean, m: bigint): bigint {
  if (m === 1n) return 0n;
  let r = 0n;
  for (const dig of d) r = (r * base + dig) % m;
  if (neg) r = (m - r) % m;
  return r;
}
