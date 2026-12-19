export function ipv4(s: bigint[]): bigint {
  const parts: bigint[][] = [[]];
  for (const c of s) {
    if (c === 46n) parts.push([]);
    else if (c >= 48n && c <= 57n) parts[parts.length - 1].push(c - 48n);
    else return -1n;
  }
  if (parts.length !== 4) return -1n;
  let result = 0n;
  for (const p of parts) {
    if (p.length < 1 || p.length > 3) return -1n;
    if (p.length > 1 && p[0] === 0n) return -1n;
    let v = 0n;
    for (const d of p) v = v * 10n + d;
    if (v > 255n) return -1n;
    result = result * 256n + v;
  }
  return result;
}
