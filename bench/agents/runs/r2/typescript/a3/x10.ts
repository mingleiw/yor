function parse(s: bigint[]): string[] | null {
  if (s.length === 0) return null;
  const fields: string[] = [];
  let cur = "";
  for (const c of s) {
    if (c === 46n) {
      if (cur.length === 0) return null;
      fields.push(cur);
      cur = "";
    } else if (c >= 48n && c <= 57n) {
      cur += String.fromCharCode(Number(c));
    } else {
      return null;
    }
  }
  if (cur.length === 0) return null;
  fields.push(cur);
  return fields;
}

export function version_compare(a: bigint[], b: bigint[]): bigint {
  const fa = parse(a);
  const fb = parse(b);
  if (fa === null || fb === null) return 2n;
  const n = Math.max(fa.length, fb.length);
  for (let i = 0; i < n; i++) {
    const x = i < fa.length ? BigInt(fa[i]) : 0n;
    const y = i < fb.length ? BigInt(fb[i]) : 0n;
    if (x < y) return -1n;
    if (x > y) return 1n;
  }
  return 0n;
}
