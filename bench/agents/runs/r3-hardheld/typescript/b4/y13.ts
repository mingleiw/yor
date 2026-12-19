export function rle_encode(s: bigint[]): bigint[] {
  for (const c of s) {
    if (c < 33n || c > 126n || (c >= 48n && c <= 57n)) return [-1n];
  }
  const out: bigint[] = [];
  let i = 0;
  while (i < s.length) {
    let j = i;
    while (j < s.length && s[j] === s[i]) j++;
    const len = j - i;
    if (len > 1) {
      for (const ch of String(len)) out.push(BigInt(ch.charCodeAt(0)));
    }
    out.push(s[i]);
    i = j;
  }
  return out;
}
