const NAMES_MONTH = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
const NAMES_DOW = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];

interface FieldSpec {
  min: number; // minimum for *, ranges
  max: number; // maximum used by * and V/N
  valMax: number; // maximum allowed for V and W
  names: string[] | null;
  nameBase: number;
}

const SPECS: FieldSpec[] = [
  { min: 0, max: 59, valMax: 59, names: null, nameBase: 0 },
  { min: 0, max: 23, valMax: 23, names: null, nameBase: 0 },
  { min: 1, max: 31, valMax: 31, names: null, nameBase: 0 },
  { min: 1, max: 12, valMax: 12, names: NAMES_MONTH, nameBase: 1 },
  { min: 0, max: 6, valMax: 7, names: NAMES_DOW, nameBase: 0 },
];

function isDigits(t: string): boolean {
  return t.length > 0 && /^[0-9]+$/.test(t);
}

// Parse a value V or W; returns null if invalid.
function parseValue(t: string, spec: FieldSpec): number | null {
  if (isDigits(t)) {
    const v = BigInt(t);
    if (v < BigInt(spec.min) || v > BigInt(spec.valMax)) return null;
    return Number(v);
  }
  if (spec.names !== null) {
    const idx = spec.names.indexOf(t);
    if (idx >= 0) return idx + spec.nameBase;
  }
  return null;
}

// Parse a step N; returns null if invalid.
function parseStep(t: string): number | null {
  if (!isDigits(t)) return null;
  const v = BigInt(t);
  if (v < 1n) return null;
  if (v > 1000n) return 1000; // larger than any range; behaves the same
  return Number(v);
}

function parseItem(item: string, spec: FieldSpec, out: Set<number>): boolean {
  if (item.length === 0) return false;
  const slashParts = item.split("/");
  if (slashParts.length > 2) return false;
  let lo: number;
  let hi: number;
  let step = 1;
  const left = slashParts[0];
  if (slashParts.length === 2) {
    const st = parseStep(slashParts[1]);
    if (st === null) return false;
    step = st;
  }
  if (left === "*") {
    lo = spec.min;
    hi = spec.max;
  } else {
    const dashParts = left.split("-");
    if (dashParts.length > 2) return false;
    if (dashParts.length === 2) {
      const v = parseValue(dashParts[0], spec);
      const w = parseValue(dashParts[1], spec);
      if (v === null || w === null) return false;
      if (v > w) return false;
      lo = v;
      hi = w;
    } else {
      const v = parseValue(dashParts[0], spec);
      if (v === null) return false;
      if (slashParts.length === 2) {
        // V/N == V-M/N with M the field maximum
        if (v > spec.max) return false;
        lo = v;
        hi = spec.max;
      } else {
        lo = v;
        hi = v;
      }
    }
  }
  for (let x = lo; x <= hi; x += step) out.add(x);
  return true;
}

function parseField(field: string, spec: FieldSpec): Set<number> | null {
  const out = new Set<number>();
  const items = field.split(",");
  for (const it of items) {
    if (!parseItem(it, spec, out)) return null;
  }
  return out;
}

function isLeap(y: number): boolean {
  return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
}

function daysInMonth(y: number, m: number): number {
  const d = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1];
  return m === 2 && isLeap(y) ? 29 : d;
}

const LIMIT = 52595999;

export function cron_next(expr: bigint[], start: bigint): bigint {
  let s = "";
  for (const c of expr) {
    const code = Number(c);
    const ok =
      code === 32 ||
      (code >= 48 && code <= 57) ||
      (code >= 65 && code <= 90) ||
      code === 42 || code === 44 || code === 45 || code === 47;
    if (!ok) return -2n;
    s += String.fromCharCode(code);
  }
  const fields = s.split(" ").filter((f) => f.length > 0);
  if (fields.length !== 5) return -2n;
  const sets: Set<number>[] = [];
  for (let k = 0; k < 5; k++) {
    const st = parseField(fields[k], SPECS[k]);
    if (st === null) return -2n;
    sets.push(st);
  }
  // day of week 7 -> 0
  if (sets[4].has(7)) {
    sets[4].delete(7);
    sets[4].add(0);
  }
  const domStar = fields[2][0] === "*";
  const dowStar = fields[4][0] === "*";
  const useOr = !domStar && !dowStar;

  const minutes = Array.from(sets[0]).sort((a, b) => a - b);
  const hours = Array.from(sets[1]).sort((a, b) => a - b);

  const st = Number(start);
  const startDay = Math.floor(st / 1440);
  // walk days from day 0, keep y/m/d
  let y = 2000;
  let m = 1;
  let d = 1;
  let day = 0;
  // fast-forward to startDay
  while (true) {
    const yd = isLeap(y) ? 366 : 365;
    if (day + yd <= startDay) {
      day += yd;
      y++;
    } else break;
  }
  while (true) {
    const md = daysInMonth(y, m);
    if (day + md <= startDay) {
      day += md;
      m++;
    } else break;
  }
  d = 1 + (startDay - day);
  day = startDay;
  while (y <= 2099) {
    const dow = (6 + day) % 7;
    if (sets[3].has(m)) {
      const domOk = sets[2].has(d);
      const dowOk = sets[4].has(dow);
      const dayOk = useOr ? domOk || dowOk : domOk && dowOk;
      if (dayOk) {
        for (const h of hours) {
          for (const mi of minutes) {
            const t = day * 1440 + h * 60 + mi;
            if (t > st) {
              if (t > LIMIT) return -1n;
              return BigInt(t);
            }
          }
        }
      }
    }
    // advance a day
    day++;
    d++;
    if (d > daysInMonth(y, m)) {
      d = 1;
      m++;
      if (m > 12) {
        m = 1;
        y++;
      }
    }
  }
  return -1n;
}
