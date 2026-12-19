export function rle_decode(s: bigint[]): bigint[] {
  const out: bigint[] = [];
  const isDigit = (c: bigint): boolean => c >= 48n && c <= 57n;
  let i = 0;
  const n = s.length;
  while (i < n) {
    // parse count
    if (!isDigit(s[i])) return [-1n];
    if (s[i] === 48n) return [-1n]; // zero or leading zero
    let count = 0;
    let digits = 0;
    while (i < n && isDigit(s[i])) {
      count = count * 10 + Number(s[i] - 48n);
      digits++;
      i++;
      if (digits > 3) return [-1n];
    }
    if (count < 1 || count > 999) return [-1n];
    if (i >= n) return [-1n]; // character missing
    const c = s[i];
    if (c < 33n || c > 126n || isDigit(c)) return [-1n];
    i++;
    for (let k = 0; k < count; k++) out.push(c);
  }
  return out;
}
