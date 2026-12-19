function leapsUpTo(n: bigint): bigint {
  // number of leap years in [1, n], n >= 0
  if (n <= 0n) return 0n;
  return n / 4n - n / 100n + n / 400n;
}
export function leap_count(y1: bigint, y2: bigint): bigint {
  if (y2 <= y1) return 0n;
  return leapsUpTo(y2 - 1n) - leapsUpTo(y1 - 1n);
}
