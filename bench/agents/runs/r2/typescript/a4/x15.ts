export function free_slots(busy: bigint[], lo: bigint, hi: bigint, minlen: bigint): bigint[] {
  const iv: [bigint, bigint][] = [];
  for (let i = 0; i + 1 < busy.length; i += 2) {
    let s = busy[i];
    let e = busy[i + 1];
    if (s >= e) continue;
    if (s < lo) s = lo;
    if (e > hi) e = hi;
    if (s >= e) continue;
    iv.push([s, e]);
  }
  iv.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  const out: bigint[] = [];
  let cur = lo;
  const emit = (x: bigint, y: bigint): void => {
    if (x < y && y - x >= minlen) out.push(x, y);
  };
  for (const [s, e] of iv) {
    if (s > cur) emit(cur, s);
    if (e > cur) cur = e;
  }
  emit(cur, hi);
  return out;
}
