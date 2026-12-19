export function bookings(req: bigint[], cap: bigint): bigint[] {
  const accepted: Array<[bigint, bigint]> = [];
  const out: bigint[] = [];
  const n = Math.floor(req.length / 2);
  for (let i = 0; i < n; i++) {
    const s = req[2 * i], e = req[2 * i + 1];
    if (s >= e) { out.push(BigInt(i)); continue; }
    // candidate points where overlap count can be maximal within [s,e)
    const pts: bigint[] = [s];
    for (const [a] of accepted) if (a > s && a < e) pts.push(a);
    let maxc = 0n;
    for (const p of pts) {
      let c = 0n;
      for (const [a, b] of accepted) if (a <= p && p < b) c++;
      if (c > maxc) maxc = c;
    }
    if (maxc < cap) { accepted.push([s, e]); out.push(BigInt(i)); }
  }
  return out;
}
