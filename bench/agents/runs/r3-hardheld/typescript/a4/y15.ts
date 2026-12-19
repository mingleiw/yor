export function bookings(req: bigint[], cap: bigint): bigint[] {
  const accepted: Array<[bigint, bigint]> = [];
  const res: bigint[] = [];
  const n = Math.floor(req.length / 2);
  for (let i = 0; i < n; i++) {
    const s = req[2 * i];
    const e = req[2 * i + 1];
    if (s >= e) {
      res.push(BigInt(i));
      continue;
    }
    // candidate points where coverage within [s,e) can be maximal
    const pts: bigint[] = [s];
    for (const [a] of accepted) if (a > s && a < e) pts.push(a);
    let ok = true;
    for (const p of pts) {
      let c = 0n;
      for (const [a, b] of accepted) if (a <= p && p < b) c++;
      if (c >= cap) { ok = false; break; }
    }
    if (ok) {
      accepted.push([s, e]);
      res.push(BigInt(i));
    }
  }
  return res;
}
