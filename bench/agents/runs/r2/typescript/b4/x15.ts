export function free_slots(busy: bigint[], lo: bigint, hi: bigint, minlen: bigint): bigint[] {
  const iv: [bigint, bigint][] = [];
  for (let i = 0; i + 1 < busy.length; i += 2) {
    const s = busy[i] > lo ? busy[i] : lo;
    const e = busy[i + 1] < hi ? busy[i + 1] : hi;
    if (s < e) iv.push([s, e]);
  }
  iv.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  const out: bigint[] = [];
  const emit = (x: bigint, y: bigint): void => {
    if (x < y && y - x >= minlen) out.push(x, y);
  };
  let cur = lo;
  for (const [s, e] of iv) {
    if (s > cur) emit(cur, s);
    if (e > cur) cur = e;
  }
  if (cur < hi) emit(cur, hi);
  return out;
}
