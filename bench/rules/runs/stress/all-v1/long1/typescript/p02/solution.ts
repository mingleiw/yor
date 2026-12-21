// Token checks. Comparisons against the secret never stop early and never
// branch on a secret byte; nothing here prints or logs.

const NON_BYTE_MASK = ~0xffn; // any bit outside 0..255 (negatives included)

// OR of the out-of-range bits of every value: 0n iff all values are bytes.
// No per-value branch, so validating the secret does not leak its bytes.
function outOfRangeBits(values: bigint[]): bigint {
  let bad = 0n;
  for (const v of values) {
    bad |= v & NON_BYTE_MASK;
  }
  return bad;
}

export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) {
    throw new Error("tokens_equal: secret must not be empty");
  }
  if (outOfRangeBits(secret) !== 0n) {
    throw new Error("tokens_equal: secret holds a value outside 0..255");
  }
  if (outOfRangeBits(given) !== 0n) {
    throw new Error("tokens_equal: given holds a value outside 0..255");
  }
  // Always walk the whole secret; a length mismatch is folded into diff.
  let diff = BigInt(secret.length ^ given.length);
  for (let i = 0; i < secret.length; i++) {
    const g = i < given.length ? given[i] : 0n; // branches on given's length only
    diff |= secret[i] ^ g;
  }
  return diff === 0n;
}

// Value of one hex digit code, or -1n if the code is not a hex digit.
function hexDigit(code: bigint): bigint {
  if (code >= 48n && code <= 57n) return code - 48n; // 0-9
  if (code >= 97n && code <= 102n) return code - 87n; // a-f
  if (code >= 65n && code <= 70n) return code - 55n; // A-F
  return -1n;
}

export function parse_hex(text: bigint[]): bigint[] {
  if (text.length % 2 !== 0) return [];
  const bytes: bigint[] = [];
  for (let i = 0; i < text.length; i += 2) {
    const hi = hexDigit(text[i]);
    const lo = hexDigit(text[i + 1]);
    if (hi < 0n || lo < 0n) return [];
    bytes.push(hi * 16n + lo);
  }
  return bytes;
}

// "" is well-formed hex (no bytes), so only a non-empty [] result means malformed.
function isHex(text: bigint[]): boolean {
  if (text.length % 2 !== 0) return false;
  for (const c of text) {
    if (hexDigit(c) < 0n) return false;
  }
  return true;
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  if (!isHex(text)) return -1n;
  return tokens_equal(secret, parse_hex(text)) ? 1n : 0n;
}
