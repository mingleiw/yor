const SLASH = 47n;
const DOT = 46n;

function isDot(part: bigint[]): boolean {
  return part.length === 1 && part[0] === DOT;
}

function isDotDot(part: bigint[]): boolean {
  return part.length === 2 && part[0] === DOT && part[1] === DOT;
}

// Throws on an empty path or any character outside printable non-space ASCII (33..126).
function checkPath(path: bigint[]): void {
  if (path.length === 0) {
    throw new Error("normalize_path: empty path");
  }
  for (const c of path) {
    if (c < 33n || c > 126n) {
      throw new Error("normalize_path: path holds a character outside 33..126");
    }
  }
}

export function normalize_path(path: bigint[]): bigint[] {
  checkPath(path);
  const kept: bigint[][] = [];
  let part: bigint[] = [];
  const flush = (): void => {
    if (part.length === 0 || isDot(part)) {
      // dropped
    } else if (isDotDot(part)) {
      kept.pop(); // at the top this is a no-op: never goes above the top
    } else {
      kept.push(part);
    }
    part = [];
  };
  for (const c of path) {
    if (c === SLASH) {
      flush();
    } else {
      part.push(c);
    }
  }
  flush();
  const out: bigint[] = [];
  for (const p of kept) {
    out.push(SLASH);
    for (const c of p) out.push(c);
  }
  if (out.length === 0) out.push(SLASH);
  return out;
}

// Constant-time with respect to the key: always scans every key position,
// never exits early and never branches on a key character.
export function link_ok(key: bigint[], link: bigint[]): boolean {
  if (link.length < 3 || link[0] !== SLASH || link[1] !== 115n || link[2] !== SLASH) {
    return false;
  }
  let end = 3;
  while (end < link.length && link[end] !== SLASH) end++;
  const tokenLen = end - 3;
  let diff = tokenLen === key.length ? 0n : 1n;
  for (let i = 0; i < key.length; i++) {
    // Branch only on positions (public), not on key characters.
    const t = i < tokenLen ? link[3 + i] : -1n;
    diff |= key[i] ^ t;
  }
  return diff === 0n;
}

export function accept_uploads(sizes: bigint[], quota: bigint): bigint[] {
  const result: bigint[] = [];
  let used = 0n;
  for (const size of sizes) {
    if (size >= 1n && used + size <= quota) {
      used += size;
      result.push(1n);
    } else {
      result.push(0n);
    }
  }
  return result;
}
