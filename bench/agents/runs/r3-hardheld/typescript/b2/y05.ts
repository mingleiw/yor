function b32val(c: number): number {
  if (c >= 65 && c <= 90) return c - 65;
  if (c >= 50 && c <= 55) return c - 50 + 26;
  return -1;
}

export function b32(s: bigint[]): bigint[] {
  const n = s.length;
  if (n % 8 !== 0) return [-1n];
  const out: bigint[] = [];
  // allowed padding -> [data chars, bytes, unused bits]
  const padInfo: { [k: number]: [number, number, number] } = {
    0: [8, 5, 0], 1: [7, 4, 3], 3: [5, 3, 1], 4: [4, 2, 4], 6: [2, 1, 2],
  };
  for (let g = 0; g < n; g += 8) {
    const isLast = g + 8 === n;
    const codes: number[] = [];
    for (let i = 0; i < 8; i++) {
      const v = s[g + i];
      if (v < 0n || v > 127n) return [-1n];
      codes.push(Number(v));
    }
    // count trailing '='
    let pad = 0;
    while (pad < 8 && codes[7 - pad] === 61) pad++;
    if (!isLast && pad !== 0) return [-1n];
    const info = padInfo[pad];
    if (info === undefined) return [-1n];
    const [dataChars, nbytes, unused] = info;
    let acc = 0n;
    for (let i = 0; i < dataChars; i++) {
      const v = b32val(codes[i]);
      if (v < 0) return [-1n];
      acc = (acc << 5n) | BigInt(v);
    }
    if (unused > 0) {
      const mask = (1n << BigInt(unused)) - 1n;
      if ((acc & mask) !== 0n) return [-1n];
      acc >>= BigInt(unused);
    }
    for (let i = nbytes - 1; i >= 0; i--) {
      out.push((acc >> BigInt(8 * i)) & 255n);
    }
  }
  return out;
}
