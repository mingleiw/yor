export function parse_int(s: bigint[]): bigint {
  let i = 0;
  const n = s.length;
  while (i < n && s[i] === 32n) i++;
  let neg = false;
  if (i < n && (s[i] === 43n || s[i] === 45n)) {
    neg = s[i] === 45n;
    i++;
  }
  let v = 0n;
  let any = false;
  while (i < n && s[i] >= 48n && s[i] <= 57n) {
    v = v * 10n + (s[i] - 48n);
    any = true;
    i++;
  }
  if (!any) return 0n;
  if (neg) v = -v;
  if (v < -2147483648n) return -2147483648n;
  if (v > 2147483647n) return 2147483647n;
  return v;
}
