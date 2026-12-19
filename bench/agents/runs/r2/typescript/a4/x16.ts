function isLeap(y: number): boolean {
  return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
}

const CUM = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];

function dayOfYear(y: number, m: number, d: number): number {
  return CUM[m - 1] + d + (m > 2 && isLeap(y) ? 1 : 0);
}

// ISO weekday: Monday = 1 .. Sunday = 7. 0001-01-01 is a Monday.
function weekday(y: number, m: number, d: number): number {
  const p = y - 1;
  const days = 365 * p + Math.floor(p / 4) - Math.floor(p / 100) + Math.floor(p / 400) + dayOfYear(y, m, d) - 1;
  return (days % 7) + 1;
}

function weeksInYear(y: number): number {
  const jan1 = weekday(y, 1, 1);
  if (jan1 === 4 || (jan1 === 3 && isLeap(y))) return 53;
  return 52;
}

export function iso_week(y: bigint, m: bigint, d: bigint): bigint[] {
  const Y = Number(y), M = Number(m), D = Number(d);
  const doy = dayOfYear(Y, M, D);
  const wd = weekday(Y, M, D);
  const w = Math.floor((doy - wd + 10) / 7);
  if (w < 1) return [BigInt(Y - 1), BigInt(weeksInYear(Y - 1))];
  if (w > weeksInYear(Y)) return [BigInt(Y + 1), 1n];
  return [BigInt(Y), BigInt(w)];
}
