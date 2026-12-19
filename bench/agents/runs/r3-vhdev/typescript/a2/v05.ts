export function justify(lens: bigint[], width: bigint): bigint[] {
  for (const v of lens) {
    if (v === 0n) return [-1n];
    const L = v < 0n ? -v : v;
    if (L > width) return [-1n];
  }
  const n = lens.length;
  if (n === 0) return [];
  const len = (i: number): bigint => (lens[i] < 0n ? -lens[i] : lens[i]);
  const minGap = (i: number): bigint => (lens[i] < 0n ? 2n : 1n);
  const out: bigint[] = [];
  let i = 0;
  let lineNo = 0;
  while (i < n) {
    lineNo++;
    const start = i;
    let used = len(i);
    i++;
    while (i < n && used + minGap(i - 1) + len(i) <= width) {
      used += minGap(i - 1) + len(i);
      i++;
    }
    const end = i; // exclusive
    const count = end - start;
    const gaps: bigint[] = [];
    for (let k = start; k < end - 1; k++) gaps.push(minGap(k));
    const isLast = end === n;
    out.push(BigInt(count));
    if (isLast || count === 1) {
      for (const g of gaps) out.push(g);
      out.push(width - used);
    } else {
      const G = BigInt(gaps.length);
      const E = width - used;
      const base = E / G;
      const rem = Number(E % G);
      const Gn = gaps.length;
      for (let k = 0; k < Gn; k++) {
        let extra = base;
        if (lineNo % 2 === 1) {
          if (k < rem) extra += 1n;
        } else {
          if (k >= Gn - rem) extra += 1n;
        }
        out.push(gaps[k] + extra);
      }
      out.push(0n);
    }
  }
  return out;
}
