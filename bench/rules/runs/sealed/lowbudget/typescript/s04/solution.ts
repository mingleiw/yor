const SLASH = 47n;
const DOT = 46n;

export function normalize_path(path: bigint[]): bigint[] {
  if (path.length === 0) {
    throw new Error("invalid path: empty");
  }
  for (const c of path) {
    if (c < 33n || c > 126n) {
      throw new Error("invalid path: character outside printable ASCII 33..126");
    }
  }
  // Kept parts as [start, end) index pairs into `path`; total work is O(len(path)).
  const kept: Array<[number, number]> = [];
  let i = 0;
  const n = path.length;
  while (i <= n) {
    let j = i;
    while (j < n && path[j] !== SLASH) j++;
    const len = j - i;
    if (len === 0 || (len === 1 && path[i] === DOT)) {
      // empty or "." part: dropped
    } else if (len === 2 && path[i] === DOT && path[i + 1] === DOT) {
      if (kept.length > 0) kept.pop();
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

function inRange(c: bigint, lo: bigint, hi: bigint): number {
  return Number(c >= lo) & Number(c <= hi);
}

export function link_ok(key: bigint[], link: bigint[]): boolean {
  // Validate the key without branching on individual key characters.
  let bad = Number(key.length === 0);
  for (const c of key) {
    const ok = inRange(c, 48n, 57n) | inRange(c, 65n, 90n) | inRange(c, 97n, 122n);
    bad |= ok ^ 1;
  }
  if (bad !== 0) {
    throw new Error("invalid share key");
  }
  // Prefix "/s/" and token boundaries depend only on the (public) link.
  const prefixOk =
    link.length >= 3 && link[0] === SLASH && link[1] === 115n && link[2] === SLASH;
  let tokEnd = link.length;
  if (prefixOk) {
    for (let p = 3; p < link.length; p++) {
      if (link[p] === SLASH) {
        tokEnd = p;
        break;
      }
    }
  }
  const tokLen = prefixOk ? tokEnd - 3 : -1;
  // Constant-time comparison: always walk the whole key, accumulate differences.
  let diff = 0n;
  for (let k = 0; k < key.length; k++) {
    const t = k < tokLen ? link[3 + k] : -1n;
    diff |= t ^ key[k];
  }
  const lenDiff = Number(tokLen !== key.length);
  return prefixOk && (Number(diff !== 0n) | lenDiff) === 0;
}

export function accept_uploads(sizes: bigint[], quota: bigint): bigint[] {
  const result: bigint[] = new Array<bigint>(sizes.length);
  let used = 0n;
  for (let i = 0; i < sizes.length; i++) {
    const s = sizes[i];
    if (s >= 1n && used + s <= quota) {
      used += s;
      result[i] = 1n;
    } else {
      result[i] = 0n;
    }
  }
  return result;
}
