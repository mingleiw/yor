function isLeap(y: bigint): boolean {
  return (y % 4n === 0n && y % 100n !== 0n) || y % 400n === 0n;
}
function daysInMonth(y: bigint, m: bigint): bigint {
  const d = [31n, 28n, 31n, 30n, 31n, 30n, 31n, 31n, 30n, 31n, 30n, 31n];
  if (m === 2n && isLeap(y)) return 29n;
  return d[Number(m) - 1];
}
// weekday (0=Mon) of y-m-1
function weekdayFirst(y: bigint, m: bigint): bigint {
  const p = y - 1n;
  let days = 365n * p + p / 4n - p / 100n + p / 400n;
  for (let k = 1n; k < m; k++) days += daysInMonth(y, k);
  return ((days % 7n) + 7n) % 7n;
}
export function nth_weekday(y: bigint, m: bigint, n: bigint, wd: bigint): bigint {
  if (m < 1n || m > 12n) return 0n;
  if (n === 0n || n > 5n || n < -5n) return 0n;
  if (wd < 0n || wd > 6n) return 0n;
  const dim = daysInMonth(y, m);
  const w1 = weekdayFirst(y, m);
  if (n > 0n) {
    const first = 1n + ((wd - w1 + 7n) % 7n);
    const d = first + 7n * (n - 1n);
    return d <= dim ? d : 0n;
  } else {
    const wl = (w1 + dim - 1n) % 7n;
    const last = dim - ((wl - wd + 7n) % 7n);
    const d = last - 7n * (-n - 1n);
    return d >= 1n ? d : 0n;
  }
}
