export function round_scaled_ratio(num: bigint, den: bigint, scale: bigint): bigint {
  let p = num * scale;
  let q = den;
  if (q < 0n) {
    p = -p;
    q = -q;
  }
  // floor division
  let f = p / q;
  if (p % q !== 0n && p < 0n) f -= 1n;
  const r = p - f * q; // 0 <= r < q
  const twice = 2n * r;
  if (twice > q) return f + 1n;
  if (twice < q) return f;
  // exactly half
  const fOdd = ((f % 2n) + 2n) % 2n === 1n;
  return fOdd ? f + 1n : f;
}
