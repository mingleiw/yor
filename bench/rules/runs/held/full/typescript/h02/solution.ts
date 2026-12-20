// Recovery codes. See SPEC.md and RULES.md.
//
// Matching is branch-free and always scans every stored code, so the time taken does
// not depend on whether or where the typed code matches. Error messages never contain
// stored code values.

const CODE_MAX = 999999n;
const USED = -1n;

// 1n if a === b, else 0n, computed without branching. Callers pass values whose
// difference fits in 64 bits (codes and attempts are within -1..999999).
function equalBit(a: bigint, b: bigint): bigint {
  const d = BigInt.asUintN(64, a - b);
  const nonZero = BigInt.asUintN(64, d | BigInt.asUintN(64, -d)) >> 63n;
  return 1n - nonZero;
}

function isDigit(ch: bigint): boolean {
  return ch >= 48n && ch <= 57n;
}

function isSeparator(ch: bigint): boolean {
  return ch === 32n || ch === 45n;
}

export function has_code(codes: bigint[], attempt: bigint): boolean {
  if (codes.length === 0) {
    throw new Error("has_code: codes must not be empty");
  }
  if (attempt < 0n || attempt > CODE_MAX) {
    throw new Error("has_code: attempt must be in 0..999999");
  }
  // Range-check every entry without branching per entry; refuse once at the end.
  let bad = 0n;
  for (const c of codes) {
    bad |= BigInt(c < USED) | BigInt(c > CODE_MAX);
  }
  if (bad !== 0n) {
    throw new Error("has_code: every code must be in -1..999999");
  }
  let found = 0n;
  for (const c of codes) {
    found |= equalBit(c, attempt);
  }
  return found === 1n;
}

export function parse_code(text: bigint[]): bigint {
  let digits: bigint[];
  if (text.length === 6) {
    digits = text;
  } else if (text.length === 7 && isSeparator(text[3])) {
    digits = [...text.slice(0, 3), ...text.slice(4)];
  } else {
    return -1n;
  }
  let value = 0n;
  for (const ch of digits) {
    if (!isDigit(ch)) {
      return -1n;
    }
    value = value * 10n + (ch - 48n);
  }
  return value;
}

export function redeem(codes: bigint[], text: bigint[]): bigint[] {
  const typed = parse_code(text);
  // valid is 1n when text parsed as a code; a failed parse (-1) must never match a used code.
  const valid = BigInt(typed >= 0n);
  const result: bigint[] = new Array<bigint>(codes.length);
  let found = 0n;
  for (let i = 0; i < codes.length; i++) {
    const c = codes[i];
    const hit = equalBit(c, typed) & valid & (1n - found);
    // c when hit is 0n, -1n when hit is 1n.
    result[i] = c - hit * (c + 1n);
    found |= hit;
  }
  return result;
}
