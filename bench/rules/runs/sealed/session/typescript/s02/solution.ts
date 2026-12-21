// API key checks. See SPEC.md, RULES.md and TICKETS.md.
// Nothing in this module prints or logs (RULES.md), and stored keys never appear in error messages.

const MAX_KEY_LENGTH = 128;

function assertValidBytes(bytes: bigint[], allowEmpty: boolean, name: string): void {
  if (!allowEmpty && bytes.length === 0) {
    throw new Error(`key_status: ${name} key must not be empty`);
  }
  for (const b of bytes) {
    if (typeof b !== "bigint" || b < 0n || b > 255n) {
      throw new Error(`key_status: ${name} key holds a value outside 0..255`);
    }
  }
}

// Constant-time equality: never stops early and never branches on a byte of `stored`.
// Runs in time proportional to given.length + stored.length.
function bytesEqual(stored: bigint[], given: bigint[]): boolean {
  let diff = stored.length === given.length ? 0n : 1n;
  const n = Math.max(stored.length, given.length);
  for (let i = 0; i < n; i++) {
    const s = stored[i % stored.length]; // stored is non-empty (validated)
    const g = given.length === 0 ? 0n : given[i % given.length];
    diff |= s ^ g;
  }
  return diff === 0n;
}

export function key_status(current: bigint[], previous: bigint[], given: bigint[]): bigint {
  assertValidBytes(current, false, "current");
  assertValidBytes(previous, false, "previous");
  assertValidBytes(given, true, "given");
  // Always compare against both keys, fully.
  const isCurrent = bytesEqual(current, given);
  const isPrevious = bytesEqual(previous, given);
  if (isCurrent) return 1n;
  if (isPrevious) return 2n;
  return 0n;
}

const SCHEME = "bearer";

function lowerAscii(c: bigint): bigint {
  return c >= 65n && c <= 90n ? c + 32n : c;
}

function isKeyChar(c: bigint): boolean {
  return (
    (c >= 97n && c <= 122n) || // a-z
    (c >= 65n && c <= 90n) || // A-Z
    (c >= 48n && c <= 57n) || // 0-9
    c === 45n || // -
    c === 95n || // _
    c === 46n || // .
    c === 43n || // +
    c === 47n || // /
    c === 61n || // =
    c === 126n // ~
  );
}

export function parse_bearer(header: bigint[]): bigint[] {
  if (!Array.isArray(header)) return [];
  const prefixLength = SCHEME.length + 1;
  const keyLength = header.length - prefixLength;
  if (keyLength < 1 || keyLength > MAX_KEY_LENGTH) return [];
  for (let i = 0; i < SCHEME.length; i++) {
    const c = header[i];
    if (typeof c !== "bigint" || lowerAscii(c) !== BigInt(SCHEME.charCodeAt(i))) return [];
  }
  if (header[SCHEME.length] !== 32n) return [];
  const key: bigint[] = [];
  for (let i = prefixLength; i < header.length; i++) {
    const c = header[i];
    if (typeof c !== "bigint" || !isKeyChar(c)) return [];
    key.push(c);
  }
  return key;
}

export function check_header(current: bigint[], previous: bigint[], header: bigint[]): bigint {
  const key = parse_bearer(header);
  if (key.length === 0) return -1n;
  return key_status(current, previous, key);
}
