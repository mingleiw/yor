
export function reserve(avail: bigint[], start: bigint, length: bigint, desks: bigint): bigint[] {
  const out = avail.slice();
  const n = BigInt(avail.length);
  for (let k = start; k < start + length; k++) {
    if (k >= 0n && k < n) {
      const i = Number(k);
      out[i] = out[i] - desks;
    }
  }
  return out;
}

export function fits(avail: bigint[], length: bigint, desks: bigint): bigint[] {
  const res: bigint[] = [];
  const n = BigInt(avail.length);
  if (length < 1n || length > n) return res;
  const len = Number(length);
  // run = number of consecutive slots ending at i with >= desks free
  let run = 0;
  for (let i = 0; i < avail.length; i++) {
    if (avail[i] >= desks) run++;
    else run = 0;
    if (run >= len) res.push(BigInt(i - len + 1));
  }
  return res;
}

function isDigit(c: bigint): boolean {
  return c >= 48n && c <= 57n;
}

export function parse_time(text: bigint[]): bigint {
  const n = text.length;
  if (n !== 4 && n !== 5) return -1n;
  const hl = n - 3;
  if (text[hl] !== 58n) return -1n;
  let hour = 0n;
  for (let i = 0; i < hl; i++) {
    if (!isDigit(text[i])) return -1n;
    hour = hour * 10n + (text[i] - 48n);
  }
  const m1 = text[hl + 1];
  const m2 = text[hl + 2];
  if (!isDigit(m1) || !isDigit(m2)) return -1n;
  const minutes = (m1 - 48n) * 10n + (m2 - 48n);
  if (hour > 23n || minutes > 59n) return -1n;
  if (minutes % 15n !== 0n) return -1n;
  return 4n * hour + minutes / 15n;
}
