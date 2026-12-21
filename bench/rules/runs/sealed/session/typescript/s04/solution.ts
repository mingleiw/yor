const SLASH = 47n;
const DOT = 46n;
const QUESTION = 63n;

/** Canonical form of an upload path. Throws on an empty path or any character outside 33..126. */
export function normalize_path(path: bigint[]): bigint[] {
  if (path.length === 0) {
    throw new Error("normalize_path: empty path");
  }
  for (const c of path) {
    if (c < 33n || c > 126n) {
      throw new Error("normalize_path: path holds a character outside printable ASCII 33..126");
    }
  }
  // Ticket 2: ignore everything from the first '?' on.
  let end = path.indexOf(QUESTION);
  if (end < 0) end = path.length;

  // Kept parts as [start, stop) index pairs into `path`; total work is O(len(path)).
  const kept: Array<[number, number]> = [];
  let i = 0;
  while (i <= end) {
    let j = i;
    while (j < end && path[j] !== SLASH) j++;
    const len = j - i;
    if (len === 0 || (len === 1 && path[i] === DOT)) {
      // empty or "." part: dropped
    } else if (len === 2 && path[i] === DOT && path[i + 1] === DOT) {
      kept.pop(); // ".." never goes above the top
    } else {
      kept.push([i, j]);
    }
    i = j + 1;
  }

  const out: bigint[] = [];
  if (kept.length === 0) {
    out.push(SLASH);
    return out;
  }
  for (const [s, e] of kept) {
    out.push(SLASH);
    for (let k = s; k < e; k++) out.push(path[k]);
  }
  return out;
}

function bit(b: boolean): number {
  return b ? 1 : 0;
}

/** Folds A-Z to a-z; any other value is returned unchanged. Used on link characters only. */
function foldLinkChar(c: bigint): bigint {
  return c + 32n * BigInt(bit(c >= 65n) & bit(c <= 90n));
}

/**
 * True when `link` is `/s/<token>` or `/s/<token>/...` and the token equals `key`, ignoring A-Z/a-z case.
 * Throws (without revealing the key) on an empty key or a key that is not all ASCII letters and digits.
 * The comparison does not stop at the first mismatch and does not branch on key characters.
 */
export function link_ok(key: bigint[], link: bigint[]): boolean {
  // Validate the key without branching per character; one throw at the end.
  let bad = bit(key.length === 0);
  for (const c of key) {
    const digit = bit(c >= 48n) & bit(c <= 57n);
    const upper = bit(c >= 65n) & bit(c <= 90n);
    const lower = bit(c >= 97n) & bit(c <= 122n);
    bad |= 1 ^ (digit | upper | lower);
  }
  if (bad !== 0) {
    throw new Error("link_ok: invalid share key");
  }

  if (link.length < 3 || link[0] !== SLASH || link[1] !== 115n || link[2] !== SLASH) {
    return false;
  }
  let tokenEnd = 3;
  while (tokenEnd < link.length && link[tokenEnd] !== SLASH) tokenEnd++;
  const tokenLen = tokenEnd - 3;

  // For a valid key (letters/digits only), c | 32 is its lowercase form: digits 48..57 already have bit 32 set.
  let diff = 0n;
  for (let i = 0; i < key.length; i++) {
    const t = i < tokenLen ? foldLinkChar(link[3 + i]) : -1n;
    diff |= t ^ (key[i] | 32n);
  }
  return diff === 0n && tokenLen === key.length;
}

/** 1/0 per file: accepted when size >= 0 and it still fits in `quota`. Returns a new list. */
export function accept_uploads(sizes: bigint[], quota: bigint): bigint[] {
  const out: bigint[] = new Array<bigint>(sizes.length);
  let used = 0n;
  for (let i = 0; i < sizes.length; i++) {
    const size = sizes[i];
    if (size >= 0n && used + size <= quota) {
      used += size;
      out[i] = 1n;
    } else {
      out[i] = 0n;
    }
  }
  return out;
}
