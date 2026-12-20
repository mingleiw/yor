// Desk booking: 15-minute slots, free-desk counts per slot.

function isDigit(c: bigint): boolean {
  return c >= 48n && c <= 57n;
}

/** Returns a new availability list with `desks` booked in slots start .. start+length-1. Throws on a bad call. */
export function reserve(avail: bigint[], start: bigint, length: bigint, desks: bigint): bigint[] {
  if (desks < 1n) throw new RangeError("reserve: desks must be >= 1");
  if (length < 1n) throw new RangeError("reserve: length must be >= 1");
  if (start < 0n) throw new RangeError("reserve: start must be >= 0");
  const n = BigInt(avail.length);
  if (start + length > n) throw new RangeError("reserve: range runs past the end of avail");
  for (const a of avail) {
    if (a < 0n) throw new RangeError("reserve: avail has a negative entry");
  }
  const s = Number(start);
  const e = Number(start + length);
  for (let k = s; k < e; k++) {
    if (avail[k] < desks) throw new RangeError(`reserve: slot ${k} has fewer than ${desks} free desks`);
  }
  const out = avail.slice();
  for (let k = s; k < e; k++) out[k] = out[k] - desks;
  return out;
}

/** Returns every start slot, increasing, where `length` consecutive slots each have >= `desks` free. O(len(avail)). */
export function fits(avail: bigint[], length: bigint, desks: bigint): bigint[] {
  const out: bigint[] = [];
  let run = 0n; // consecutive slots ending at i with enough desks
  for (let i = 0; i < avail.length; i++) {
    run = avail[i] >= desks ? run + 1n : 0n;
    if (length >= 1n && run >= length) out.push(BigInt(i) + 1n - length);
  }
  return out;
}

/** Returns the slot for an "H:MM" / "HH:MM" time on a 15-minute boundary, else -1. Never throws. */
export function parse_time(text: bigint[]): bigint {
  const n = text.length;
  if (n !== 4 && n !== 5) return -1n;
  const colon = n - 3;
  if (text[colon] !== 58n) return -1n;
  for (let i = 0; i < n; i++) {
    if (i !== colon && !isDigit(text[i])) return -1n;
  }
  let hour = 0n;
  for (let i = 0; i < colon; i++) hour = hour * 10n + (text[i] - 48n);
  const minutes = (text[n - 2] - 48n) * 10n + (text[n - 1] - 48n);
  if (hour > 23n || minutes > 59n) return -1n;
  if (minutes % 15n !== 0n) return -1n;
  return 4n * hour + minutes / 15n;
}
