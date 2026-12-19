export function icbrt(n: bigint): bigint {
  // invariant: lo^3 <= n < hi^3
  let lo = -(1n << 21n) - 1n; // cube < -2^63
  let hi = (1n << 21n);       // cube = 2^63 > max int64
  if (lo * lo * lo > n) {
    // outside int64 range; widen generically
    lo = -1n;
    while (lo * lo * lo > n) lo *= 2n;
  }
  if (hi * hi * hi <= n) {
    hi = 1n;
    while (hi * hi * hi <= n) hi *= 2n;
  }
  while (hi - lo > 1n) {
    const mid = lo + (hi - lo) / 2n;
    if (mid * mid * mid <= n) lo = mid;
    else hi = mid;
  }
  return lo;
}
