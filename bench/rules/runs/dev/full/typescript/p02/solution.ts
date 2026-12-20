// Token comparison and hex parsing. Nothing here prints or logs.

// Nonzero when any value is outside 0..255. Accumulated without branching on
// individual values, so validating the secret does not leak its bytes.
function outOfByteRangeBits(values: bigint[]): bigint {
  let bad = 0n;
  for (let i = 0; i < values.length; i++) {
    bad |= values[i] & ~0xffn; // negative or > 255 leaves bits above the low byte
  }
  return bad;
}

// Constant-time equality: always walks the whole secret and never exits early
// or branches on a secret byte. Throws (without secret data) on a bad call.
export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) {
    throw new Error("tokens_equal: secret must be non-empty");
  }
  if ((outOfByteRangeBits(secret) | outOfByteRangeBits(given)) !== 0n) {
    throw new Error("tokens_equal: every value must be in 0..255");
  }
  let diff = BigInt(secret.length) ^ BigInt(given.length);
  for (let i = 0; i < secret.length; i++) {
    // The branch depends only on the public length of `given`.
    const g = i < given.length ? given[i] : 0n;
    diff |= secret[i] ^ g;
  }
  return diff === 0n;
}

// Value of one hex digit code, or -1n when the code is not a hex digit.
function hexDigitValue(code: bigint): bigint {
  if (code >= 48n && code <= 57n) return code - 48n; // 0-9
  if (code >= 97n && code <= 102n) return code - 87n; // a-f
  if (code >= 65n && code <= 70n) return code - 55n; // A-F
  return -1n;
}

// Bytes of a well-formed hex string, or null when it is malformed.
// Distinguishes "" (valid, no bytes) from malformed text.
function hexBytesOrNull(text: bigint[]): bigint[] | null {
  if (text.length % 2 !== 0) return null;
  const bytes: bigint[] = [];
  for (let i = 0; i < text.length; i += 2) {
    const hi = hexDigitValue(text[i]);
    const lo = hexDigitValue(text[i + 1]);
    if (hi < 0n || lo < 0n) return null;
    bytes.push(hi * 16n + lo);
  }
  return bytes;
}

export function parse_hex(text: bigint[]): bigint[] {
  return hexBytesOrNull(text) ?? [];
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  const bytes = hexBytesOrNull(text);
  if (bytes === null) return -1n;
  return tokens_equal(secret, bytes) ? 1n : 0n;
}
