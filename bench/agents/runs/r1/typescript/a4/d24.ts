export function max_overlap(iv: bigint[]): bigint {
  const ev: [bigint, number][] = [];
  for (let k = 0; k + 1 < iv.length; k += 2) {
    const s = iv[k], e = iv[k + 1];
    if (s >= e) continue;
    ev.push([s, 1]);
    ev.push([e, -1]);
  }
  // at equal coordinates, process ends (-1) before starts (+1)
  ev.sort((x, y) => (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : x[1] - y[1]));
  let cur = 0, best = 0;
  for (const [, d] of ev) {
    cur += d;
    if (cur > best) best = cur;
  }
  return BigInt(best);
}
