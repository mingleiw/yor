function isLeap(y: number): boolean {
  return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
}

// days since 0001-01-01 (a Monday) for Jan 1 of year y (y >= 1)
function daysBeforeYear(y: number): number {
  const p = y - 1;
  return 365 * p + Math.floor(p / 4) - Math.floor(p / 100) + Math.floor(p / 400);
}

// ISO weekday (1 = Monday .. 7 = Sunday) of Jan 1 of year y
function jan1Weekday(y: number): number {
  return (daysBeforeYear(y) % 7) + 1;
}

function weeksInYear(y: number): number {
  const w = jan1Weekday(y);
  if (w === 4 || (w === 3 && isLeap(y))) return 53;
  return 52;
}

const CUM = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];

export function iso_week(y: bigint, m: bigint, d: bigint): bigint[] {
  const Y = Number(y), M = Number(m), D = Number(d);
  let doy = CUM[M - 1] + D;
  if (M > 2 && isLeap(Y)) doy += 1;
  const wd = ((daysBeforeYear(Y) + doy - 1) % 7) + 1;
  let week = Math.floor((doy - wd + 10) / 7);
  let iy = Y;
  if (week < 1) {
    iy = Y - 1;
    week = weeksInYear(iy);
  } else if (week > weeksInYear(Y)) {
    iy = Y + 1;
    week = 1;
  }
  return [BigInt(iy), BigInt(week)];
}
