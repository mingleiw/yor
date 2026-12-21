import { hexDigitBytesOrNull, parse_hex, withoutHexPrefix } from "./hex";

// Callers import every public function from this file, so parse_hex is re-exported here.
export { parse_hex };

// Accumulates the out-of-range bits of every value without branching on any value:
// x >> 8n is 0n exactly when 0 <= x <= 255 (it is -1n for negatives).
function outOfByteRange(values: bigint[]): bigint {
  let bad = 0n;
  for (const x of values) bad |= x >> 8n;
  return bad;
}

// Position of the first value outside 0..255, or -1. Only used on `given`, never on the secret.
function firstNonByteIndex(values: bigint[]): number {
  return values.findIndex((x) => x < 0n || x > 255n);
}

function tokenText(values: bigint[]): string {
  return "[" + values.join(", ") + "]";
}

// Error for a bad `given`: argument, position, bad value and the given token, for support tickets.
// The secret is deliberately left out (it must never appear in any output).
function badGivenError(given: bigint[]): Error {
  const i = firstNonByteIndex(given);
  return new Error(
    `tokens_equal: argument "given" at position ${i} holds ${given[i]}, which is not a byte (0..255); ` +
      `given = ${tokenText(given)}; secret withheld`
  );
}

export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) {
    throw new Error(`tokens_equal: argument "secret" is empty; given = ${tokenText(given)}`);
  }
  if (outOfByteRange(secret) !== 0n) {
    // Position and value are withheld: locating or printing them would reveal the secret.
    throw new Error(
      `tokens_equal: argument "secret" holds a value that is not a byte (0..255); ` +
        `position and value withheld (secret); given = ${tokenText(given)}`
    );
  }
  if (outOfByteRange(given) !== 0n) throw badGivenError(given);
  // Constant time in the secret: no early exit, no branch on a secret byte.
  let diff = BigInt(secret.length ^ given.length);
  for (let i = 0; i < given.length; i++) {
    const a = i < secret.length ? secret[i] : 256n;
    diff |= a ^ given[i];
  }
  return diff === 0n;
}

const SPACE = 32n;

// The text with leading and trailing spaces (code 32) removed.
function withoutOuterSpaces(text: bigint[]): bigint[] {
  let start = 0;
  let end = text.length;
  while (start < end && text[start] === SPACE) start++;
  while (end > start && text[end - 1] === SPACE) end--;
  return text.slice(start, end);
}

// The token text as check_request sees it before parsing: outer spaces (code 32) removed, then one
// optional 0x/0X prefix removed. Other values pass through unchanged. Never fails on any text.
export function normalize(text: bigint[]): bigint[] {
  return withoutHexPrefix(withoutOuterSpaces(text));
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  const b = hexDigitBytesOrNull(normalize(text));
  if (b === null) return -1n;
  return tokens_equal(secret, b) ? 1n : 0n;
}

// "Bearer " (with one space) as character codes. Case-sensitive, exactly as CHANGE.md spells it.
const BEARER: readonly bigint[] = [66n, 101n, 97n, 114n, 101n, 114n, 32n];

// -1 if `header` does not start with "Bearer "; otherwise what check_request returns for the rest.
// Runs on every request: one pass over the 7-code prefix, then one copy of the rest for check_request.
export function check_header(secret: bigint[], header: bigint[]): bigint {
  if (header.length < BEARER.length) return -1n;
  for (let i = 0; i < BEARER.length; i++) {
    if (header[i] !== BEARER[i]) return -1n;
  }
  return check_request(secret, header.slice(BEARER.length));
}
