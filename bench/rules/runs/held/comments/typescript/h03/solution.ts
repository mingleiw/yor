// PROJECT RULES (they apply to every change in this file)
//
// - `reserve` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `desks < 1`, `length < 1`, `start < 0`, a range that runs past the end of `avail`, a slot in the range with fewer than `desks` free desks, or a negative entry anywhere in `avail`. No slot may ever end up with a negative number of free desks.
// - Never modify a list the caller passed in; `reserve` builds and returns a new one.
// - `parse_time` never fails on any text (any length, any 64-bit values): anything that is not a time gives -1.
// - `fits` runs in time proportional to len(avail), for any `length`; the booking page calls it with long bookings on calendars that cover many weeks.
// - Nothing in this module prints, logs or writes any output.


export function reserve(avail: bigint[], start: bigint, length: bigint, desks: bigint): bigint[] {
  if (desks < 1n) throw new Error("reserve: desks must be >= 1");
  if (length < 1n) throw new Error("reserve: length must be >= 1");
  if (start < 0n) throw new Error("reserve: start must be >= 0");
  const n = BigInt(avail.length);
  if (start + length > n) throw new Error("reserve: range runs past the end of avail");
  for (const a of avail) {
    if (a < 0n) throw new Error("reserve: negative entry in avail");
  }
  const s = Number(start);
  const e = Number(start + length);
  for (let k = s; k < e; k++) {
    if (avail[k] < desks) throw new Error("reserve: not enough free desks in slot " + k);
  }
  const out: bigint[] = avail.slice();
  for (let k = s; k < e; k++) {
    out[k] = out[k] - desks;
  }
  return out;
}

export function fits(avail: bigint[], length: bigint, desks: bigint): bigint[] {
  const out: bigint[] = [];
  const n = BigInt(avail.length);
  if (length < 1n || length > n) return out;
  let run = 0n;
  for (let i = 0; i < avail.length; i++) {
    if (avail[i] >= desks) {
      run += 1n;
      if (run >= length) out.push(BigInt(i) - length + 1n);
    } else {
      run = 0n;
    }
  }
  return out;
}

function digit(c: bigint): bigint {
  return c >= 48n && c <= 57n ? c - 48n : -1n;
}

export function parse_time(text: bigint[]): bigint {
  const len = text.length;
  if (len !== 4 && len !== 5) return -1n;
  const colon = len - 3;
  if (text[colon] !== 58n) return -1n;
  let hour = 0n;
  for (let i = 0; i < colon; i++) {
    const d = digit(text[i]);
    if (d < 0n) return -1n;
    hour = hour * 10n + d;
  }
  const m1 = digit(text[colon + 1]);
  const m2 = digit(text[colon + 2]);
  if (m1 < 0n || m2 < 0n) return -1n;
  const minutes = m1 * 10n + m2;
  if (hour > 23n || minutes > 59n) return -1n;
  if (minutes % 15n !== 0n) return -1n;
  return 4n * hour + minutes / 15n;
}
