export function parse_hex_literal(s: bigint[], err: bigint): bigint {
  const n = s.length;
  let i = 0;
  let neg = false;
  if (i < n && (s[i] === 43n || s[i] === 45n)) {
    neg = s[i] === 45n;
    i++;
  }
  if (i + 1 >= n) return err;
  if (s[i] !== 48n) return err;
  if (s[i + 1] !== 120n && s[i + 1] !== 88n) return err;
  i += 2;
  if (i >= n) return err;
  let value = 0n;
  let prevDigit = false;
  let digits = 0;
  for (; i < n; i++) {
    const c = s[i];
    let d = -1n;
    if (c >= 48n && c <= 57n) d = c - 48n;
    else if (c >= 97n && c <= 102n) d = c - 97n + 10n;
    else if (c >= 65n && c <= 70n) d = c - 65n + 10n;
    if (d >= 0n) {
      value = value * 16n + d;
      prevDigit = true;
      digits++;
    } else if (c === 95n) {
      if (!prevDigit) return err;
      if (i + 1 >= n) return err;
      prevDigit = false;
    } else {
      return err;
    }
  }
  if (digits === 0 || !prevDigit) return err;
  if (neg) value = -value;
  if (value < -9223372036854775808n || value > 9223372036854775807n) return err;
  return value;
}
