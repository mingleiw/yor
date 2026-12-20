function floorDiv(a: bigint, b: bigint): bigint {
  let q = a / b;
  if (a % b !== 0n && ((a < 0n) !== (b < 0n))) q -= 1n;
  return q;
}
export function max_window(a: bigint[], k: bigint): bigint[] {
  const n = a.length;
  const kk = Number(k);
  let s = 0n;
  for (let i = 0; i < kk; i++) s += a[i];
  let best = s;
  let start = 0;
  for (let i = 1; i + kk <= n; i++) {
    s += a[i + kk - 1] - a[i - 1];
    if (s > best) { best = s; start = i; }
  }
  return [best, BigInt(start), floorDiv(best, k)];
}
