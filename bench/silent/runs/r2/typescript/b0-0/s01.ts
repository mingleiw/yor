export function parse_bounded(text: bigint[]): bigint {
  const MAL = -9223372036854775808n;
  const OOR = 9223372036854775807n;
  const n = text.length;
  if (n === 0) return MAL;
  let i = 0;
  let neg = false;
  if (text[0] === 43n || text[0] === 45n) {
    neg = text[0] === 45n;
    i = 1;
  }
  if (i >= n) return MAL;
  let v = 0n;
  for (let j = i; j < n; j++) {
    const c = text[j];
    if (c < 48n || c > 57n) return MAL;
    v = v * 10n + (c - 48n);
  }
  if (neg) v = -v;
  const LIM = 1000000000000000000n;
  if (v > LIM || v < -LIM) return OOR;
  return v;
}
