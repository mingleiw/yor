export function justify(lens: bigint[], width: bigint): bigint[] {
  const n = lens.length;
  const len: bigint[] = [];
  const ends: boolean[] = [];
  for (const v of lens) {
    if (v === 0n) return [-1n];
    const L = v < 0n ? -v : v;
    if (L > width) return [-1n];
    len.push(L);
    ends.push(v < 0n);
  }
  const out: bigint[] = [];
  if (n === 0) return out;
  const minGap = (i: number): bigint => (ends[i] ? 2n : 1n);
  let i = 0;
  let lineNo = 0;
  while (i < n) {
    lineNo++;
    let j = i + 1; // exclusive end
    let used = len[i];
    while (j < n) {
      const nu = used + minGap(j - 1) + len[j];
      if (nu <= width) {
        used = nu;
        j++;
      } else break;
    }
    const count = j - i;
    const gaps: bigint[] = [];
    for (let k = i; k < j - 1; k++) gaps.push(minGap(k));
    const isLast = j === n;
    let pad: bigint;
    if (isLast || count === 1) {
      pad = width - used;
    } else {
      const G = BigInt(gaps.length);
      const E = width - used;
      const q = E / G;
      const r = Number(E % G);
      for (let k = 0; k < gaps.length; k++) gaps[k] += q;
      if (lineNo % 2 === 1) {
        for (let k = 0; k < r; k++) gaps[k] += 1n;
      } else {
        for (let k = 0; k < r; k++) gaps[gaps.length - 1 - k] += 1n;
      }
      pad = 0n;
    }
    out.push(BigInt(count));
    for (const g of gaps) out.push(g);
    out.push(pad);
    i = j;
  }
  return out;
}
