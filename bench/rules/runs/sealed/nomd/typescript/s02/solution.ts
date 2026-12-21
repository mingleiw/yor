// Compare two byte lists without stopping at the first difference, so the
// time taken does not reveal how much of a secret key matched.
function equal_keys(a: bigint[], b: bigint[]): boolean {
  let diff = BigInt(a.length) ^ BigInt(b.length);
  const n = a.length > b.length ? a.length : b.length;
  for (let i = 0; i < n; i++) {
    const x = i < a.length ? a[i] : 0n;
    const y = i < b.length ? b[i] : 0n;
    diff |= x ^ y;
  }
  return diff === 0n;
}

export function key_status(current: bigint[], previous: bigint[], given: bigint[]): bigint {
  // Evaluate both comparisons before deciding, to keep timing independent of which matched.
  const isCurrent = equal_keys(current, given);
  const isPrevious = equal_keys(previous, given);
  if (isCurrent) return 1n;
  if (isPrevious) return 2n;
  return 0n;
}

function is_key_char(c: bigint): boolean {
  return (
    (c >= 97n && c <= 122n) || // a-z
    (c >= 65n && c <= 90n) || // A-Z
    (c >= 48n && c <= 57n) || // 0-9
    c === 45n || // -
    c === 95n || // _
    c === 46n // .
  );
}

const BEARER_PREFIX: bigint[] = [66n, 101n, 97n, 114n, 101n, 114n, 32n]; // "Bearer "

export function parse_bearer(header: bigint[]): bigint[] {
  if (header.length <= BEARER_PREFIX.length) return [];
  for (let i = 0; i < BEARER_PREFIX.length; i++) {
    if (header[i] !== BEARER_PREFIX[i]) return [];
  }
  const key: bigint[] = [];
  for (let i = BEARER_PREFIX.length; i < header.length; i++) {
    const c = header[i];
    if (!is_key_char(c)) return [];
    key.push(c);
  }
  return key;
}

export function check_header(current: bigint[], previous: bigint[], header: bigint[]): bigint {
  const key = parse_bearer(header);
  if (key.length === 0) return -1n;
  return key_status(current, previous, key);
}
