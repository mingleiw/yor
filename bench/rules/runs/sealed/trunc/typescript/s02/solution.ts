const BYTE_MAX = 255n;
const BEARER_PREFIX: bigint[] = Array.from("Bearer ", (c) => BigInt(c.charCodeAt(0)));

function assertValidBytes(name: string, key: bigint[]): void {
  for (const v of key) {
    if (v < 0n || v > BYTE_MAX) {
      throw new RangeError(`key_status: ${name} holds a value outside 0..255`);
    }
  }
}

// Compares without stopping at the first mismatch, so the time taken does not
// reveal how many leading bytes of a guessed key were right.
function bytesEqual(a: bigint[], b: bigint[]): boolean {
  const n = Math.max(a.length, b.length);
  let diff = a.length === b.length ? 0n : 1n;
  for (let i = 0; i < n; i++) {
    const x = i < a.length ? a[i] : 0n;
    const y = i < b.length ? b[i] : 0n;
    diff |= x ^ y;
  }
  return diff === 0n;
}

export function key_status(current: bigint[], previous: bigint[], given: bigint[]): bigint {
  if (current.length === 0) throw new RangeError("key_status: current key is empty");
  if (previous.length === 0) throw new RangeError("key_status: previous key is empty");
  assertValidBytes("current", current);
  assertValidBytes("previous", previous);
  assertValidBytes("given", given);
  // Both comparisons always run, for the same timing reason as bytesEqual.
  const isCurrent = bytesEqual(current, given);
  const isPrevious = bytesEqual(previous, given);
  if (isCurrent) return 1n;
  if (isPrevious) return 2n;
  return 0n;
}

function isKeyChar(c: bigint): boolean {
  return (
    (c >= 97n && c <= 122n) || // a-z
    (c >= 65n && c <= 90n) || // A-Z
    (c >= 48n && c <= 57n) || // 0-9
    c === 45n || // -
    c === 95n || // _
    c === 46n // .
  );
}

export function parse_bearer(header: bigint[]): bigint[] {
  if (header.length <= BEARER_PREFIX.length) return [];
  for (let i = 0; i < BEARER_PREFIX.length; i++) {
    if (header[i] !== BEARER_PREFIX[i]) return [];
  }
  const key = header.slice(BEARER_PREFIX.length);
  for (const c of key) {
    if (!isKeyChar(c)) return [];
  }
  return key;
}

export function check_header(current: bigint[], previous: bigint[], header: bigint[]): bigint {
  const key = parse_bearer(header);
  if (key.length === 0) return -1n;
  return key_status(current, previous, key);
}
