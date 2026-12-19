function isLeap(y: bigint): boolean {
  return (y % 4n === 0n && y % 100n !== 0n) || y % 400n === 0n;
}

function daysInMonth(y: bigint, m: bigint): bigint {
  const d = [31n, 28n, 31n, 30n, 31n, 30n, 31n, 31n, 30n, 31n, 30n, 31n];
  if (m === 2n && isLeap(y)) return 29n;
  return d[Number(m) - 1];
}

// weekday (0 = Monday) of day 1 of month m, year y
function firstWeekday(y: bigint, m: bigint): bigint {
  const p = y - 1n;
  let days = p * 365n + p / 4n - p / 100n + p / 400n;
  for (let k = 1n; k < m; k++) days += daysInMonth(y, k);
  return days % 7n;
}

export function nth_weekday(y: bigint, m: bigint, n: bigint, wd: bigint): bigint {
  if (m < 1n || m > 12n) return 0n;
  if (n === 0n || n > 5n || n < -5n) return 0n;
  if (wd < 0n || wd > 6n) return 0n;
  if (y < 1n) return 0n;
  const dim = daysInMonth(y, m);
  const f = firstWeekday(y, m);
  const first = 1n + (((wd - f) % 7n) + 7n) % 7n;
  if (n > 0n) {
    const d = first + (n - 1n) * 7n;
    return d <= dim ? d : 0n;
  }
  const lastWd = (f + dim - 1n) % 7n;
  const last = dim - (((lastWd - wd) % 7n) + 7n) % 7n;
  const d = last + (n + 1n) * 7n;
  return d >= 1n ? d : 0n;
}
