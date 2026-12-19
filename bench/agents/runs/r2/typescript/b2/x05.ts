function b64val(c: number): number {
  if (c >= 65 && c <= 90) return c - 65;
  if (c >= 97 && c <= 122) return c - 97 + 26;
  if (c >= 48 && c <= 57) return c - 48 + 52;
  if (c === 43) return 62;
  if (c === 47) return 63;
  return -1;
}

export function b64(s: bigint[]): bigint[] {
  const n = s.length;
  if (n % 4 !== 0) return [-1n];
  const out: bigint[] = [];
  for (let g = 0; g < n; g += 4) {
    const last = g + 4 === n;
    const c = [Number(s[g]), Number(s[g + 1]), Number(s[g + 2]), Number(s[g + 3])];
    let pad = 0;
    if (last) {
      if (c[3] === 61) {
        pad = 1;
        if (c[2] === 61) pad = 2;
      }
    }
    const v: number[] = [];
    for (let i = 0; i < 4 - pad; i++) {
      const x = b64val(c[i]);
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
