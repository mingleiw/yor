const PAD_TO_BYTES: { [k: number]: number } = { 6: 1, 4: 2, 3: 3, 1: 4 };

export function b32(s: bigint[]): bigint[] {
  const n = s.length;
  if (n % 8 !== 0) return [-1n];
  const out: bigint[] = [];
  for (let g = 0; g < n; g += 8) {
    const isLast = g + 8 === n;
    // count trailing padding
    let pad = 0;
    while (pad < 8 && s[g + 7 - pad] === 61n) pad++;
    if (pad > 0 && !isLast) return [-1n];
    let nbytes = 5;
    if (pad > 0) {
      const b = PAD_TO_BYTES[pad];
      if (b === undefined) return [-1n];
      nbytes = b;
    }
    const nchars = 8 - pad;
    let acc = 0n;
    for (let i = 0; i < nchars; i++) {
      const c = s[g + i];
      let v: bigint;
      if (c >= 65n && c <= 90n) v = c - 65n;
      else if (c >= 50n && c <= 55n) v = c - 50n + 26n;
      else return [-1n];
      acc = (acc << 5n) | v;
    }
    const totalBits = BigInt(nchars * 5);
    const usedBits = BigInt(nbytes * 8);
    const unused = totalBits - usedBits;
    if ((acc & ((1n << unused) - 1n)) !== 0n) return [-1n];
    acc >>= unused;
    for (let i = nbytes - 1; i >= 0; i--) {
      out.push((acc >> BigInt(i * 8)) & 0xffn);
    }
  }
  return out;
}
