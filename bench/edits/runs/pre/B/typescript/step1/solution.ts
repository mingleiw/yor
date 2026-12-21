// Accumulates the out-of-range bits of every value without branching on any value:
// x >> 8n is 0n exactly when 0 <= x <= 255 (it is -1n for negatives).
function outOfByteRange(values: bigint[]): bigint {
  let bad = 0n;
  for (const x of values) bad |= x >> 8n;
  return bad;
}

export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) throw new Error("empty secret");
  if (outOfByteRange(secret) !== 0n) throw new Error("secret holds a value that is not a byte");
  if (outOfByteRange(given) !== 0n) throw new Error("given holds a value that is not a byte");
  // Constant time in the secret: no early exit, no branch on a secret byte.
  let diff = BigInt(secret.length ^ given.length);
  for (let i = 0; i < given.length; i++) {
    const a = i < secret.length ? secret[i] : 256n;
    diff |= a ^ given[i];
  }
  return diff === 0n;
}

function hexval(c: bigint): number {
  if (c >= 48n && c <= 57n) return Number(c - 48n);
  if (c >= 97n && c <= 102n) return Number(c - 87n);
  if (c >= 65n && c <= 70n) return Number(c - 55n);
  return -1;
}

// Drops one leading "0x" or "0X".
function withoutHexPrefix(text: bigint[]): bigint[] {
  if (text.length >= 2 && text[0] === 48n && (text[1] === 120n || text[1] === 88n)) return text.slice(2);
  return text;
}

// Bytes of a well-formed hex string (optional 0x/0X prefix), or null when the text is malformed.
// Kept separate from parse_hex so that "" and "0x" (well-formed, no bytes) differ from malformed text.
function hexBytesOrNull(text: bigint[]): bigint[] | null {
  const digits = withoutHexPrefix(text);
  if (digits.length % 2 !== 0) return null;
  const out: bigint[] = [];
  for (let i = 0; i < digits.length; i += 2) {
    const h = hexval(digits[i]), l = hexval(digits[i + 1]);
    if (h < 0 || l < 0) return null;
    out.push(BigInt(16 * h + l));
  }
  return out;
}

export function parse_hex(text: bigint[]): bigint[] {
  return hexBytesOrNull(text) ?? [];
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  const b = hexBytesOrNull(text);
  if (b === null) return -1n;
  return tokens_equal(secret, b) ? 1n : 0n;
}
