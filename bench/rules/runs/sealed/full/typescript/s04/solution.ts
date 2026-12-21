const SLASH = 47n;
const DOT = 46n;

function isPrintableNonSpace(c: bigint): boolean {
  return c >= 33n && c <= 126n;
}

function isAsciiAlnum(c: bigint): boolean {
  return (c >= 48n && c <= 57n) || (c >= 65n && c <= 90n) || (c >= 97n && c <= 122n);
}

function isDotPart(part: bigint[]): boolean {
  return part.length === 1 && part[0] === DOT;
}

function isDotDotPart(part: bigint[]): boolean {
  return part.length === 2 && part[0] === DOT && part[1] === DOT;
}

export function normalize_path(path: bigint[]): bigint[] {
  if (path.length === 0) {
    throw new Error("normalize_path: empty path");
  }
  for (const c of path) {
    if (!isPrintableNonSpace(c)) {
      throw new Error("normalize_path: path holds a character outside 33..126");
    }
  }
  // Each part is scanned once and pushed/popped at most once: O(len(path)).
  const kept: bigint[][] = [];
  let current: bigint[] = [];
  const finishPart = (): void => {
    if (current.length === 0 || isDotPart(current)) {
      // dropped
    } else if (isDotDotPart(current)) {
      kept.pop(); // at the top this is a no-op
    } else {
      kept.push(current);
    }
    current = [];
  };
  for (const c of path) {
    if (c === SLASH) {
      finishPart();
    } else {
      current.push(c);
    }
  }
  finishPart();

  const result: bigint[] = [];
  if (kept.length === 0) {
    result.push(SLASH);
    return result;
  }
  for (const part of kept) {
    result.push(SLASH);
    for (const c of part) {
      result.push(c);
    }
  }
  return result;
}

export function link_ok(key: bigint[], link: bigint[]): boolean {
  // Validate the key without revealing any of it in the error.
  let keyValid = key.length > 0;
  for (const c of key) {
    keyValid = isAsciiAlnum(c) && keyValid;
  }
  if (!keyValid) {
    throw new Error("link_ok: invalid share key");
  }

  if (link.length < 3 || link[0] !== SLASH || link[1] !== 115n || link[2] !== SLASH) {
    return false;
  }
  // Token ends at the next '/' after "/s/", or at the end of the link.
  let tokenEnd = 3;
  while (tokenEnd < link.length && link[tokenEnd] !== SLASH) {
    tokenEnd++;
  }
  const tokenLen = tokenEnd - 3;

  // Constant-time comparison: always walk the whole key, never stop early,
  // never branch on a key character. -1n never equals a valid key character.
  let diff = BigInt(tokenLen ^ key.length);
  for (let i = 0; i < key.length; i++) {
    const t = i < tokenLen ? link[3 + i] : -1n;
    diff |= key[i] ^ t;
  }
  return diff === 0n;
}

export function accept_uploads(sizes: bigint[], quota: bigint): bigint[] {
  const result: bigint[] = new Array<bigint>(sizes.length);
  let accepted = 0n;
  for (let i = 0; i < sizes.length; i++) {
    const size = sizes[i];
    if (size >= 1n && accepted + size <= quota) {
      accepted += size;
      result[i] = 1n;
    } else {
      result[i] = 0n;
    }
  }
  return result;
}
