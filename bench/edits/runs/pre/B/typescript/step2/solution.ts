import { hexBytesOrNull, parse_hex } from "./hex";

// Callers import every public function from this file, so parse_hex is re-exported here.
export { parse_hex };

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

export function check_request(secret: bigint[], text: bigint[]): bigint {
  const b = hexBytesOrNull(text);
  if (b === null) return -1n;
  return tokens_equal(secret, b) ? 1n : 0n;
}
