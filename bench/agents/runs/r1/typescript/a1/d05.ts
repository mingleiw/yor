export function max_subarray(a: bigint[]): bigint {
  if (a.length === 0) return 0n;
  let best = a[0];
  let cur = a[0];
  for (let i = 1; i < a.length; i++) {
    const x = a[i];
    cur = cur + x > x ? cur + x : x;
    if (cur > best) best = cur;
  }
  return best;
}
