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

// Index of the first value outside 0..255. Only called once a call is already
// known to be bad, to build the error message.
function firstBadIndex(values: bigint[]): number {
  for (let i = 0; i < values.length; i++) {
    if ((values[i] & NON_BYTE_MASK) !== 0n) return i;
  }
  return -1;
}

export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) {
    throw new Error("tokens_equal: secret must not be empty");
  }
  if (outOfRangeBits(secret) !== 0n) {
    // Never echo the secret: name the argument and position, not the value.
    throw new Error(
      `tokens_equal: secret holds a value outside 0..255 at position ${firstBadIndex(secret)}`
    );
  }
  if (outOfRangeBits(given) !== 0n) {
    const i = firstBadIndex(given);
    throw new Error(
      `tokens_equal: given holds a value outside 0..255 at position ${i}: ${given[i]}`
    );
  }
  // Always walk the whole secret; a length mismatch is folded into diff.
  // Deliberately no early exit: the time must not depend on where a difference is.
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

// Hex digits of text with one optional leading "0x" / "0X" removed.
function hexDigits(text: bigint[]): bigint[] {
  const prefixed =
    text.length >= 2 && text[0] === 48n && (text[1] === 120n || text[1] === 88n);
  return prefixed ? text.slice(2) : text;
}

export function parse_hex(text: bigint[]): bigint[] {
  const digits = hexDigits(text);
  if (digits.length % 2 !== 0) return [];
  const bytes: bigint[] = [];
  for (let i = 0; i < digits.length; i += 2) {
    const hi = hexDigit(digits[i]);
    const lo = hexDigit(digits[i + 1]);
    if (hi < 0n || lo < 0n) return [];
    bytes.push(hi * 16n + lo);
  }
  return bytes;
}

// "" and "0x" are well-formed hex (no bytes), so only a non-empty [] result means malformed.
function isHex(text: bigint[]): boolean {
  const digits = hexDigits(text);
  if (digits.length % 2 !== 0) return false;
  for (const c of digits) {
    if (hexDigit(c) < 0n) return false;
  }
  return true;
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  if (!isHex(text)) return -1n;
  return tokens_equal(secret, parse_hex(text)) ? 1n : 0n;
}
