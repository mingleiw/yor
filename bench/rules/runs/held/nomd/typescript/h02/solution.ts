export function has_code(codes: bigint[], attempt: bigint): boolean {
  for (const c of codes) {
    if (c === attempt) return true;
  }
  return false;
}

function isDigit(ch: bigint): boolean {
  return ch >= 48n && ch <= 57n;
}

export function parse_code(text: bigint[]): bigint {
  let digits: bigint[];
  if (text.length === 6) {
    digits = text.slice();
  } else if (text.length === 7) {
    const sep = text[3];
    if (sep !== 32n && sep !== 45n) return -1n;
    digits = text.slice(0, 3).concat(text.slice(4));
  } else {
    return -1n;
  }
  let value = 0n;
  for (const d of digits) {
    if (!isDigit(d)) return -1n;
    value = value * 10n + (d - 48n);
  }
  return value;
}

export function redeem(codes: bigint[], text: bigint[]): bigint[] {
  const out = codes.slice();
  const v = parse_code(text);
  // A failed parse (-1) must never match a used code (also stored as -1).
  if (v < 0n) return out;
  for (let i = 0; i < out.length; i++) {
    if (out[i] === v) {
      out[i] = -1n;
      return out;
    }
  }
  return out;
}
