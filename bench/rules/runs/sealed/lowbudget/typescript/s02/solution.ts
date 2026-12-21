// Branch-free range check: v >> 8n is 0n exactly when 0 <= v <= 255.
function outOfByteRange(values: bigint[]): bigint {
  let bad = 0n;
  for (let i = 0; i < values.length; i++) {
    bad |= values[i] >> 8n;
  }
  return bad;
}

// Returns 1n when given equals stored, else 0n. Time depends only on the
// lengths, never on where the first differing byte is.
function equalsConstantTime(stored: bigint[], given: bigint[]): bigint {
  let diff = stored.length === given.length ? 0n : 1n;
  const n = Math.max(stored.length, given.length);
  for (let i = 0; i < n; i++) {
    const s = i < stored.length ? stored[i] : 0n;
    const g = i < given.length ? given[i] : 0n;
    diff |= s ^ g;
  }
  // diff is in 0..255; (diff - 1) >> 8 is -1 only when diff is 0.
  return ((diff - 1n) >> 8n) & 1n;
}

export function key_status(current: bigint[], previous: bigint[], given: bigint[]): bigint {
  if (current.length === 0 || previous.length === 0) {
    throw new Error("key_status: stored keys must be non-empty");
  }
  const bad = outOfByteRange(current) | outOfByteRange(previous) | outOfByteRange(given);
  if (bad !== 0n) {
    throw new Error("key_status: key values must be in 0..255");
  }
  // Always compare against both keys.
  const isCurrent = equalsConstantTime(current, given);
  const isPrevious = equalsConstantTime(previous, given);
  return isCurrent + (1n - isCurrent) * isPrevious * 2n;
}

const BEARER_PREFIX: bigint[] = Array.from("Bearer ", (ch) => BigInt(ch.charCodeAt(0)));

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
