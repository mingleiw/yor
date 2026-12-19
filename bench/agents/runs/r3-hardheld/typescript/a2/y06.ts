export function icbrt(n: bigint): bigint {
  // invariant: lo^3 <= n < hi^3
  let lo = -2097153n; // (-2097153)^3 < -2^63
  let hi = 2097153n; // 2097153^3 > 2^63-1
  while (hi - lo > 1n) {
    // floor midpoint for possibly negative values
    let mid = (lo + hi) / 2n;
    if ((lo + hi) < 0n && (lo + hi) % 2n !== 0n) mid -= 1n;
    if (mid * mid * mid <= n) lo = mid;
    else hi = mid;
  }
  return lo;
}
