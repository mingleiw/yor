const KEY_CHARS = new Set<bigint>(
  Array.from("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.").map((c) => BigInt(c.charCodeAt(0))));
// The scheme word, lower case; a header letter matches when (code | 32) equals it, so "Bearer", "bearer", "BEARER" all match.
const SCHEME: bigint[] = Array.from("bearer").map((c) => BigInt(c.charCodeAt(0)));
const SPACE = 32n;

function diff(stored: bigint[], given: bigint[]): bigint {
  // every byte of `given` is compared, whatever the stored key holds
  let d = BigInt(stored.length ^ given.length);
  for (let i = 0; i < given.length; i++) {
    const a = i < stored.length ? stored[i] : 256n;
    d |= a ^ given[i];
  }
  return d;
}

export function key_status(current: bigint[], previous: bigint[], given: bigint[]): bigint {
  if (current.length === 0) throw new Error("key_status: current key is empty");
  if (previous.length === 0) throw new Error("key_status: previous key is empty");
  const named: [string, bigint[]][] = [["current", current], ["previous", previous], ["given", given]];
  // Name the argument and position only; never key bytes (stored keys must not leak).
  for (const [name, key] of named)
    for (let i = 0; i < key.length; i++)
      if (key[i] < 0n || key[i] > 255n)
        throw new Error("key_status: " + name + " key holds a value that is not a byte at position " + i);
  // Both comparisons always run, to full length, so timing does not depend on where keys differ.
  const isCurrent = diff(current, given) === 0n;
  const isPrevious = diff(previous, given) === 0n;
  return isCurrent ? 1n : isPrevious ? 2n : 0n;
}

export function parse_bearer(header: bigint[]): bigint[] {
  if (header.length < 8) return [];
  for (let i = 0; i < SCHEME.length; i++) if ((header[i] | 32n) !== SCHEME[i]) return [];
  if (header[6] !== SPACE) return [];
  const key = header.slice(7);
  for (const c of key) if (!KEY_CHARS.has(c)) return [];
  return key;
}

export function check_header(current: bigint[], previous: bigint[], header: bigint[]): bigint {
  const key = parse_bearer(header);
  if (key.length === 0) return -1n;
  return key_status(current, previous, key);
}
