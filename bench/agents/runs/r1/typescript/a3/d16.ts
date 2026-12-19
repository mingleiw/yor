export function digit_sum(n: bigint, b: bigint): bigint {
  let s = 0n;
  let x = n < 0n ? -n : n;
  while (x > 0n) {
    s += x % b;
    x /= b;
  }
  return s;
}
