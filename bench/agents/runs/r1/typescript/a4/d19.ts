export function clamp_add(a: bigint, b: bigint, lo: bigint, hi: bigint): bigint {
  const s = a + b;
  if (s < lo) return lo;
  if (s > hi) return hi;
  return s;
}
