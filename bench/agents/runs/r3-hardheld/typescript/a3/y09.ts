function isLeap(y: bigint): boolean {
  return (y % 4n === 0n && y % 100n !== 0n) || y % 400n === 0n;
}

function daysInMonth(y: bigint, m: bigint): bigint {
  const t = [31n, 28n, 31n, 30n, 31n, 30n, 31n, 31n, 30n, 31n, 30n, 31n];
  if (m === 2n && isLeap(y)) return 29n;
  return t[Number(m) - 1];
}

function valid(y: bigint, m: bigint, d: bigint): boolean {
  if (y < 1n || y > 9999n) return false;
  if (m < 1n || m > 12n) return false;
  if (d < 1n || d > daysInMonth(y, m)) return false;
  return true;
}

// Days since a fixed epoch (proleptic Gregorian), Howard Hinnant's algorithm.
function dayNumber(y: bigint, m: bigint, d: bigint): bigint {
  const yy = m <= 2n ? y - 1n : y;
  const era = yy / 400n; // yy >= 0 here since y >= 1
  const yoe = yy - era * 400n;
  const mp = m > 2n ? m - 3n : m + 9n;
  const doy = (153n * mp + 2n) / 5n + d - 1n;
  const doe = yoe * 365n + yoe / 4n - yoe / 100n + doy;
  return era * 146097n + doe;
}

export function days_between(y1: bigint, m1: bigint, d1: bigint, y2: bigint, m2: bigint, d2: bigint): bigint[] {
  if (!valid(y1, m1, d1) || !valid(y2, m2, d2)) return [1n, 0n];
  return [0n, dayNumber(y2, m2, d2) - dayNumber(y1, m1, d1)];
}
