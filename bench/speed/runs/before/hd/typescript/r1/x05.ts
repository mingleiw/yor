function val(c: bigint): number {
  if (c >= 65n && c <= 90n) return Number(c - 65n);
  if (c >= 97n && c <= 122n) return Number(c - 97n) + 26;
  if (c >= 48n && c <= 57n) return Number(c - 48n) + 52;
  if (c === 43n) return 62;
  if (c === 47n) return 63;
  return -1;
}

export function b64(s: bigint[]): bigint[] {
  const n = s.length;
  if (n % 4 !== 0) return [-1n];
  const out: bigint[] = [];
  const EQ = 61n;
  for (let g = 0; g < n; g += 4) {
    const last = g + 4 === n;
    let pad = 0;
    if (last && s[g + 3] === EQ) {
      pad = s[g + 2] === EQ ? 2 : 1;
    }
    const v: number[] = [];
    for (let j = 0; j < 4 - pad; j++) {
      const x = val(s[g + j]);
      if (x < 0) return [-1n];
      v.push(x);
    }
    if (pad === 0) {
      const bits = (v[0] << 18) | (v[1] << 12) | (v[2] << 6) | v[3];
      out.push(BigInt((bits >> 16) & 255), BigInt((bits >> 8) & 255), BigInt(bits & 255));
    } else if (pad === 1) {
      if ((v[2] & 3) !== 0) return [-1n];
      const bits = (v[0] << 18) | (v[1] << 12) | (v[2] << 6);
      out.push(BigInt((bits >> 16) & 255), BigInt((bits >> 8) & 255));
    } else {
      if ((v[1] & 15) !== 0) return [-1n];
      const bits = (v[0] << 18) | (v[1] << 12);
      out.push(BigInt((bits >> 16) & 255));
    }
  }
  return out;
}
