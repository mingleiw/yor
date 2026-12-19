export function gcd_all(a: bigint[]): bigint {
  let g = 0n;
  for (const v of a) {
    let x = v < 0n ? -v : v;
    let y = g;
    while (x !== 0n) { const t = y % x; y = x; x = t; }
    g = y;
  }
  return g;
}
