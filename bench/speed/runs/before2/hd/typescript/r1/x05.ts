function val(c: bigint): number {
  const x = Number(c);
  if (x >= 65 && x <= 90) return x - 65;
  if (x >= 97 && x <= 122) return x - 97 + 26;
  if (x >= 48 && x <= 57) return x - 48 + 52;
  if (x === 43) return 62;
  if (x === 47) return 63;
  return -1;
}

export function b64(s: bigint[]): bigint[] {
  const n = s.length;
  if (n % 4 !== 0) return [-1n];
  const out: bigint[] = [];
  const EQ = 61n;
  for (let g = 0; g < n; g += 4) {
    const last = g + 4 === n;
    const c = [s[g], s[g + 1], s[g + 2], s[g + 3]];
    const v = c.map(val);
    if (v[0] < 0 || v[1] < 0) return [-1n];
    if (v[2] >= 0 && v[3] >= 0) {
      const w = (v[0] << 18) | (v[1] << 12) | (v[2] << 6) | v[3];
      out.push(BigInt((w >> 16) & 255), BigInt((w >> 8) & 255), BigInt(w & 255));
    } else if (last && v[2] >= 0 && c[3] === EQ) {
      if ((v[2] & 3) !== 0) return [-1n];
      const w = (v[0] << 18) | (v[1] << 12) | (v[2] << 6);
      out.push(BigInt((w >> 16) & 255), BigInt((w >> 8) & 255));
    } else if (last && c[2] === EQ && c[3] === EQ) {
      if ((v[1] & 15) !== 0) return [-1n];
      const w = (v[0] << 18) | (v[1] << 12);
      out.push(BigInt((w >> 16) & 255));
    } else {
      return [-1n];
    }
  }
  return out;
}
