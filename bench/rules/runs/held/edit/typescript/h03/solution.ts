export function reserve(avail: bigint[], start: bigint, length: bigint, desks: bigint): bigint[] {
  if (avail.some((a) => a < 0n)) throw new Error("negative number of free desks");
  if (desks < 1n) throw new Error("desks must be at least 1");
  if (length < 1n) throw new Error("length must be at least 1");
  if (start < 0n || start > BigInt(avail.length) - length) throw new Error("range runs outside the day");
  const s = Number(start), e = Number(start + length);
  for (let k = s; k < e; k++) if (avail[k] < desks) throw new Error("not enough free desks");
  const out = avail.slice();
  for (let k = s; k < e; k++) out[k] -= desks;
  return out;
}

export function fits(avail: bigint[], length: bigint, desks: bigint): bigint[] {
  const out: bigint[] = [];
  let run = 0n;
  for (let i = 0; i < avail.length; i++) {
    run = avail[i] >= desks ? run + 1n : 0n;
    if (run >= length) out.push(BigInt(i) - length + 1n);
  }
  return out;
}

const COLON = 58n, SPACE = 32n, LOWER_A = 97n, LOWER_P = 112n, LOWER_M = 109n;

// Lower-cases an ASCII letter code; any other value is returned unchanged.
function lowerCode(c: bigint): bigint {
  return c >= 65n && c <= 90n ? c + 32n : c;
}

// Reads `H:MM` or `HH:MM` (digits 0-9 only, minutes 00..59) into [hour, minutes]; null if malformed.
// The hour range is checked by the caller, since it depends on whether there is an am/pm suffix.
function clockParts(text: bigint[]): [bigint, bigint] | null {
  const n = text.length;
  if ((n !== 4 && n !== 5) || text[n - 3] !== COLON) return null;
  for (let i = 0; i < n; i++) if (i !== n - 3 && (text[i] < 48n || text[i] > 57n)) return null;
  const d = (i: number): bigint => text[i] - 48n;
  const h = n === 4 ? d(0) : 10n * d(0) + d(1);
  const m = 10n * d(n - 2) + d(n - 1);
  if (m > 59n) return null;
  return [h, m];
}

// Slot that starts at hour:minutes on a 24-hour clock, or -1 if minutes is not a multiple of 15.
function slotAt(hour: bigint, minutes: bigint): bigint {
  return minutes % 15n === 0n ? 4n * hour + minutes / 15n : -1n;
}

export function parse_time(text: bigint[]): bigint {
  const n = text.length;
  if (n >= 2) {
    const half = lowerCode(text[n - 2]);
    if ((half === LOWER_A || half === LOWER_P) && lowerCode(text[n - 1]) === LOWER_M) {
      let body = text.slice(0, n - 2);
      if (body.length > 0 && body[body.length - 1] === SPACE) body = body.slice(0, body.length - 1);
      const parts = clockParts(body);
      if (parts === null || parts[0] < 1n || parts[0] > 12n) return -1n;
      // 12 am is hour 0, 12 pm is hour 12; any other pm hour adds 12.
      const hour = (parts[0] % 12n) + (half === LOWER_P ? 12n : 0n);
      return slotAt(hour, parts[1]);
    }
  }
  const parts = clockParts(text);
  if (parts === null || parts[0] > 23n) return -1n;
  return slotAt(parts[0], parts[1]);
}
