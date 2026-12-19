function isLeap(y: bigint): boolean {
  return (y % 4n === 0n && y % 100n !== 0n) || y % 400n === 0n;
}

function daysIn(y: bigint, m: bigint): bigint {
  const t = [31n, 28n, 31n, 30n, 31n, 30n, 31n, 31n, 30n, 31n, 30n, 31n];
  if (m === 2n && isLeap(y)) return 29n;
  return t[Number(m - 1n)];
}

export function add_months(y: bigint, m: bigint, d: bigint, k: bigint): bigint[] {
  const total = y * 12n + (m - 1n) + k;
  let ny = total / 12n;
  let r = total % 12n;
  if (r < 0n) { r += 12n; ny -= 1n; }
  if (ny < 1n || ny > 9999n) return [0n, 0n, 0n];
  const nm = r + 1n;
  const dim = daysIn(ny, nm);
  const nd = d > dim ? dim : d;
  return [ny, nm, nd];
}
