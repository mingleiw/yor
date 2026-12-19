function b64val(c: number): number {
  if (c >= 65 && c <= 90) return c - 65;
  if (c >= 97 && c <= 122) return c - 97 + 26;
  if (c >= 48 && c <= 57) return c - 48 + 52;
  if (c === 43) return 62;
  if (c === 47) return 63;
  return -1;
}

export function b64(s: bigint[]): bigint[] {
  const bad: bigint[] = [-1n];
  const n = s.length;
  if (n % 4 !== 0) return bad;
  const out: bigint[] = [];
  for (let g = 0; g < n; g += 4) {
    const last = g + 4 === n;
    const cs: number[] = [];
    for (let i = 0; i < 4; i++) {
      const v = s[g + i];
      if (v < 0n || v > 127n) return bad;
      cs.push(Number(v));
    }
    let pad = 0;
    if (last) {
      if (cs[3] === 61) {
        pad = 1;
        if (cs[2] === 61) pad = 2;
      }
    }
    const vals: number[] = [];
    for (let i = 0; i < 4 - pad; i++) {
      const v = b64val(cs[i]);
      if (v < 0) return bad; // includes '=' in wrong place
      vals.push(v);
    }
    if (pad === 0) {
      const x = (vals[0] << 18) | (vals[1] << 12) | (vals[2] << 6) | vals[3];
      out.push(BigInt((x >> 16) & 255), BigInt((x >> 8) & 255), BigInt(x & 255));
    } else if (pad === 1) {
      if ((vals[2] & 3) !== 0) return bad;
      const x = (vals[0] << 18) | (vals[1] << 12) | (vals[2] << 6);
      out.push(BigInt((x >> 16) & 255), BigInt((x >> 8) & 255));
    } else {
      if ((vals[1] & 15) !== 0) return bad;
      const x = (vals[0] << 18) | (vals[1] << 12);
      out.push(BigInt((x >> 16) & 255));
    }
  }
  return out;
}
