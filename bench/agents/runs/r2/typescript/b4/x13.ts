export function rle_decode(s: bigint[]): bigint[] {
  const out: bigint[] = [];
  const n = s.length;
  let i = 0;
  const isDigit = (c: bigint): boolean => c >= 48n && c <= 57n;
  while (i < n) {
    const start = i;
    while (i < n && isDigit(s[i])) i++;
    const len = i - start;
    if (len === 0) return [-1n]; // count missing
    if (s[start] === 48n) return [-1n]; // zero or leading zero
    if (len > 3) return [-1n]; // too large (>= 1000)
    let count = 0;
    for (let k = start; k < i; k++) count = count * 10 + Number(s[k] - 48n);
    if (count < 1 || count > 999) return [-1n];
    if (i >= n) return [-1n]; // character missing
    const c = s[i];
    if (c < 33n || c > 126n || isDigit(c)) return [-1n];
    i++;
    for (let k = 0; k < count; k++) out.push(c);
  }
  return out;
}
