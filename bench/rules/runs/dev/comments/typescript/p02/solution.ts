// PROJECT RULES (they apply to every change in this file)
//
// - Comparing anything against the secret takes the same time wherever the first difference is: never stop at the first mismatching byte and never branch on a secret byte (`tokens_equal` and `check_request`).
// - Never reveal the secret: no secret bytes in error messages, logs or any other output.
// - `tokens_equal` refuses a bad call loudly (raise an exception / throw / panic): an empty `secret`, or any value in `secret` or `given` outside 0..255.
// - `parse_hex` and `check_request` never fail on any text (any length, any 64-bit values): malformed text gives `[]` and -1.
// - Nothing in this module prints, logs or writes any output.

// Non-zero iff some value is outside 0..255 (v >> 8n is 0 exactly for 0..255;
// negatives shift to -1). Accumulates without branching per value.
function outOfByteRange(values: bigint[]): bigint {
  let bad = 0n;
  for (let i = 0; i < values.length; i++) {
    bad |= values[i] >> 8n;
  }
  return bad;
}

export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) {
    throw new Error("tokens_equal: secret must be non-empty");
  }
  if ((outOfByteRange(secret) | outOfByteRange(given)) !== 0n) {
    // Message deliberately names no value.
    throw new Error("tokens_equal: byte value outside 0..255");
  }
  // Length is not secret; fold the length difference into the accumulator and
  // always scan the whole secret, never exiting early.
  let diff = BigInt(secret.length ^ given.length);
  for (let i = 0; i < secret.length; i++) {
    const g = i < given.length ? given[i] : 0n;
    diff |= secret[i] ^ g;
  }
  return diff === 0n;
}

function hexDigit(c: bigint): bigint {
  if (c >= 48n && c <= 57n) return c - 48n; // 0-9
  if (c >= 97n && c <= 102n) return c - 87n; // a-f
  if (c >= 65n && c <= 70n) return c - 55n; // A-F
  return -1n;
}

// Returns the bytes, or null if the text is not well-formed hex.
function parseHexOrNull(text: bigint[]): bigint[] | null {
  if (text.length % 2 !== 0) return null;
  const out: bigint[] = [];
  for (let i = 0; i < text.length; i += 2) {
    const hi = hexDigit(text[i]);
    const lo = hexDigit(text[i + 1]);
    if (hi < 0n || lo < 0n) return null;
    out.push(hi * 16n + lo);
  }
  return out;
}

export function parse_hex(text: bigint[]): bigint[] {
  const bytes = parseHexOrNull(text);
  return bytes === null ? [] : bytes;
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  const bytes = parseHexOrNull(text);
  if (bytes === null) return -1n;
  return tokens_equal(secret, bytes) ? 1n : 0n;
}
