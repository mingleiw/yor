const MINS = [0, 0, 1, 1, 0];
const MAXS = [59, 23, 31, 12, 6];
const MONTH_NAMES = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
const DOW_NAMES = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];

function isDigits(s: string): boolean {
  return s.length > 0 && /^[0-9]+$/.test(s);
}

// Parse a value V/W for field f. Returns null if invalid. Range: field range, dow 0..7.
function parseValue(s: string, f: number): number | null {
  if (isDigits(s)) {
    const v = BigInt(s);
    const lo = BigInt(MINS[f]);
    const hi = BigInt(f === 4 ? 7 : MAXS[f]);
    if (v < lo || v > hi) return null;
    return Number(v);
  }
  if (f === 3) {
    const k = MONTH_NAMES.indexOf(s);
    if (k >= 0) return k + 1;
  }
  if (f === 4) {
    const k = DOW_NAMES.indexOf(s);
    if (k >= 0) return k;
  }
  return null;
}

function parseField(field: string, f: number): Set<number> | null {
  const items = field.split(",");
  const out = new Set<number>();
  const min = MINS[f];
  const max = MAXS[f];
  for (const item of items) {
    if (item.length === 0) return null;
    const slashParts = item.split("/");
    if (slashParts.length > 2) return null;
    let lo: number, hi: number, step = 1;
    const base = slashParts[0];
    if (slashParts.length === 2) {
      const ns = slashParts[1];
      if (!isDigits(ns)) return null;
      const nb = BigInt(ns);
      if (nb < 1n) return null;
      step = nb > 1000n ? 1000 : Number(nb);
    }
    if (base === "*") {
      lo = min;
      hi = max;
    } else {
      const dash = base.split("-");
      if (dash.length === 1) {
        const v = parseValue(dash[0], f);
        if (v === null) return null;
        if (slashParts.length === 2) {
          if (v > max) return null; // e.g. 7/N in dow
          lo = v;
          hi = max;
        } else {
          lo = v;
          hi = v;
        }
      } else if (dash.length === 2) {
        const v = parseValue(dash[0], f);
        const w = parseValue(dash[1], f);
        if (v === null || w === null) return null;
        if (v > w) return null;
        lo = v;
        hi = w;
      } else {
        return null;
      }
    }
    for (let x = lo; x <= hi; x += step) {
      out.add(f === 4 && x === 7 ? 0 : x);
    }
  }
  return out;
}

const LAST = 52595999;

function isLeap(y: number): boolean {
  return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
}

export function cron_next(expr: bigint[], start: bigint): bigint {
  let s = "";
  for (const c of expr) {
    const n = Number(c);
    const ok =
      n === 32 || (n >= 48 && n <= 57) || (n >= 65 && n <= 90) || n === 42 || n === 44 || n === 45 || n === 47;
    if (!ok) return -2n;
    s += String.fromCharCode(n);
  }
  const fields = s.split(" ").filter((x) => x.length > 0);
  if (fields.length !== 5) return -2n;
  const sets: Set<number>[] = [];
  for (let f = 0; f < 5; f++) {
    const st = parseField(fields[f], f);
    if (st === null) return -2n;
    sets.push(st);
  }
  const domStar = fields[2][0] === "*";
  const dowStar = fields[4][0] === "*";
  const useOr = !domStar && !dowStar;

  const minutes = [...sets[0]].sort((a, b) => a - b);
  const hours = [...sets[1]].sort((a, b) => a - b);
  const times: number[] = [];
  for (const h of hours) for (const m of minutes) times.push(h * 60 + m);

  const t0 = Number(start) + 1;
  if (t0 > LAST) return -1n;
  const day0 = Math.floor(t0 / 1440);
  const tod0 = t0 % 1440;

  const mdays = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  let d = 0;
  for (let y = 2000; y <= 2099; y++) {
    for (let mo = 1; mo <= 12; mo++) {
      const len = mo === 2 && isLeap(y) ? 29 : mdays[mo - 1];
      if (d + len <= day0) {
        d += len;
        continue;
      }
      if (!sets[3].has(mo)) {
        d += len;
        continue;
      }
      for (let dom = 1; dom <= len; dom++, d++) {
        if (d < day0) continue;
        const dow = (6 + d) % 7;
        const a = sets[2].has(dom);
        const b = sets[4].has(dow);
        const match = useOr ? a || b : a && b;
        if (!match) continue;
        for (const t of times) {
          if (d === day0 && t < tod0) continue;
          return BigInt(d * 1440 + t);
        }
      }
    }
  }
  return -1n;
}
