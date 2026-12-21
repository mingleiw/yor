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

// Position of the first value outside 0..255. Only called after a call has
// already been refused, so it never runs on a valid secret.
function firstOutOfByteRange(values: bigint[]): number {
  for (let i = 0; i < values.length; i++) {
    if (values[i] < 0n || values[i] > 255n) return i;
  }
  return -1;
}

// Constant-time equality: always walks the whole secret and never exits early
// or branches on a secret byte. Throws on a bad call; the message names the
// argument and position, and gives the bad value only for `given`. It never
// includes secret bytes or either token.
export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) {
    throw new Error("tokens_equal: argument 'secret' must be non-empty");
  }
  if (outOfByteRangeBits(secret) !== 0n) {
    const at = firstOutOfByteRange(secret);
    throw new Error(
      `tokens_equal: argument 'secret' has a value outside 0..255 at position ${at} (value withheld)`
    );
  }
  if (outOfByteRangeBits(given) !== 0n) {
    const at = firstOutOfByteRange(given);
    throw new Error(
      `tokens_equal: argument 'given' has value ${given[at]} outside 0..255 at position ${at}`
    );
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
// An optional "0x" or "0X" prefix is skipped; "0x" alone is the empty string.
function hexBytesOrNull(text: bigint[]): bigint[] | null {
  const start =
    text.length >= 2 && text[0] === 48n && (text[1] === 120n || text[1] === 88n) ? 2 : 0;
  if ((text.length - start) % 2 !== 0) return null;
  const bytes: bigint[] = [];
  for (let i = start; i < text.length; i += 2) {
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
