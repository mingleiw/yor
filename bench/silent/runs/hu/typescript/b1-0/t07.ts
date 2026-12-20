export function percentile_permille(xs: bigint[], q: bigint): bigint {
  const s = xs.slice().sort((p, r) => (p < r ? -1 : p > r ? 1 : 0));
  const n = BigInt(s.length);
  const num = q * (n - 1n);
  const den = 1000n;
  const i = num / den;
  const rem = num % den;
  const ii = Number(i);
  if (rem === 0n) return s[ii];
  const lo = s[ii];
  const diff = s[ii + 1] - lo; // >= 0
  return lo + (diff * rem) / den; // non-negative operand, truncation == floor
}
