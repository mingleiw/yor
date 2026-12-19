function isLeap(y: number): boolean {
  return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
}
const DIM = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
function dim(y: number, m: number): number {
  return m === 2 && isLeap(y) ? 29 : DIM[m - 1];
}
// days since 0001-01-01 (that day = 0)
function toDays(y: number, m: number, d: number): number {
  const yy = y - 1;
  let n = yy * 365 + Math.floor(yy / 4) - Math.floor(yy / 100) + Math.floor(yy / 400);
  for (let i = 1; i < m; i++) n += dim(y, i);
  return n + d - 1;
}
function fromDays(n: number): [number, number, number] {
  // estimate year
  let y = Math.floor(n / 365.2425) + 1;
  if (y < 1) y = 1;
  while (y > 1 && toDays(y, 1, 1) > n) y--;
  while (toDays(y + 1, 1, 1) <= n) y++;
  let rem = n - toDays(y, 1, 1);
  let m = 1;
  while (rem >= dim(y, m)) {
    rem -= dim(y, m);
    m++;
  }
  return [y, m, rem + 1];
}
const MIN_DAY = 0;
const MAX_DAY = toDays(9999, 12, 31);
const SAT2000 = toDays(2000, 1, 1);
// 0 = Monday .. 6 = Sunday
function weekday(n: number): number {
  // 2000-01-01 is Saturday (5)
  return (((n - SAT2000 + 5) % 7) + 7) % 7;
}

export function business_day(y: bigint, m: bigint, d: bigint, n: bigint, hol: bigint[]): bigint[] {
  const single = new Set<number>(); // day numbers
  const yearly = new Set<number>(); // month*100+day
  for (const hb of hol) {
    if (hb < 0n || hb > 99999999n) return [-1n, -1n, -1n];
    const h = Number(hb);
    const Y = Math.floor(h / 10000);
    const M = Math.floor(h / 100) % 100;
    const D = h % 100;
    if (M < 1 || M > 12 || D < 1) return [-1n, -1n, -1n];
    if (Y >= 1) {
      if (D > dim(Y, M)) return [-1n, -1n, -1n];
      single.add(toDays(Y, M, D));
    } else {
      if (D > (M === 2 ? 29 : DIM[M - 1])) return [-1n, -1n, -1n];
      yearly.add(M * 100 + D);
    }
  }
  const isHoliday = (day: number): boolean => {
    if (day < MIN_DAY || day > MAX_DAY) return false;
    if (single.has(day)) return true;
    if (yearly.size === 0) return false;
    const [, mm, dd] = fromDays(day);
    return yearly.has(mm * 100 + dd);
  };
  const isBusiness = (day: number): boolean => {
    const w = weekday(day);
    if (w >= 5) return false;
    if (isHoliday(day)) return false;
    if (w === 4 && isHoliday(day + 1)) return false; // Saturday holiday observed Friday
    if (w === 0 && isHoliday(day - 1)) return false; // Sunday holiday observed Monday
    return true;
  };
  const OUT = [0n, 0n, 0n];
  let cur = toDays(Number(y), Number(m), Number(d));
  let k = Number(n);
  if (k === 0) {
    while (!isBusiness(cur)) {
      cur++;
      if (cur > MAX_DAY) return OUT;
    }
  } else if (k > 0) {
    while (k > 0) {
      cur++;
      if (cur > MAX_DAY) return OUT;
      if (isBusiness(cur)) k--;
    }
  } else {
    while (k < 0) {
      cur--;
      if (cur < MIN_DAY) return OUT;
      if (isBusiness(cur)) k++;
    }
  }
  const [ry, rm, rd] = fromDays(cur);
  return [BigInt(ry), BigInt(rm), BigInt(rd)];
}
