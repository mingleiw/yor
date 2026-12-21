const BYTE_MAX = 255n;
const BEARER_PREFIX: bigint[] = [66n, 101n, 97n, 114n, 101n, 114n, 32n]; // "Bearer "

// Returns 1 if any value lies outside 0..255, else 0. Accumulates without branching on values.
function outOfRangeFlag(values: bigint[]): number {
  let bad = 0;
  for (const v of values) {
    bad |= Number(v < 0n) | Number(v > BYTE_MAX);
  }
  return bad;
}

// Returns 1 if stored equals given, else 0. Time depends only on the lengths, never on
// where the first difference is; never branches on a byte value.
function equalFlag(stored: bigint[], given: bigint[]): number {
  let diff = BigInt(stored.length ^ given.length);
  const n = Math.max(stored.length, given.length);
  for (let i = 0; i < n; i++) {
    const a = i < stored.length ? stored[i] : 0n;
    const b = i < given.length ? given[i] : 0n;
    diff |= a ^ b;
  }
  return Number(diff === 0n);
}

export function key_status(current: bigint[], previous: bigint[], given: bigint[]): bigint {
  if (current.length === 0 || previous.length === 0) {
    throw new Error("key_status: stored key must not be empty");
  }
  const bad = outOfRangeFlag(current) | outOfRangeFlag(previous) | outOfRangeFlag(given);
  if (bad !== 0) {
    throw new Error("key_status: key value outside 0..255");
  }
  // Always compare against both keys.
  const isCurrent = equalFlag(current, given);
  const isPrevious = equalFlag(previous, given);
  // 1 if current matches; otherwise 2 if previous matches; otherwise 0.
  return BigInt(isCurrent + (1 - isCurrent) * isPrevious * 2);
}

function isKeyChar(c: bigint): boolean {
  return (
    (c >= 97n && c <= 122n) || // a-z
    (c >= 65n && c <= 90n) || // A-Z
    (c >= 48n && c <= 57n) || // 0-9
    c === 45n || c === 95n || c === 46n // - _ .
  );
}

export function parse_bearer(header: bigint[]): bigint[] {
  if (!Array.isArray(header) || header.length <= BEARER_PREFIX.length) {
    return [];
  }
  for (let i = 0; i < BEARER_PREFIX.length; i++) {
    if (header[i] !== BEARER_PREFIX[i]) {
      return [];
    }
  }
  for (let i = BEARER_PREFIX.length; i < header.length; i++) {
    const c = header[i];
    if (typeof c !== "bigint" || !isKeyChar(c)) {
      return [];
    }
  }
  return header.slice(BEARER_PREFIX.length);
}

export function check_header(current: bigint[], previous: bigint[], header: bigint[]): bigint {
  const key = parse_bearer(header);
  if (key.length === 0) {
    return -1n;
  }
  return key_status(current, previous, key);
}
