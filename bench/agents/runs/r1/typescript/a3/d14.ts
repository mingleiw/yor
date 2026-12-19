export function trap_water(h: bigint[]): bigint {
  const n = h.length;
  if (n === 0) return 0n;
  const left: bigint[] = new Array(n);
  const right: bigint[] = new Array(n);
  let m = h[0];
  for (let i = 0; i < n; i++) { if (h[i] > m) m = h[i]; left[i] = m; }
  m = h[n - 1];
  for (let i = n - 1; i >= 0; i--) { if (h[i] > m) m = h[i]; right[i] = m; }
  let total = 0n;
  for (let i = 0; i < n; i++) {
    const level = left[i] < right[i] ? left[i] : right[i];
    total += level - h[i];
  }
  return total;
}
