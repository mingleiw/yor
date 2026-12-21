const SLASH = 47n;
const DOT = 46n;

export function normalize_path(path: bigint[]): bigint[] {
  const parts: bigint[][] = [];
  let cur: bigint[] = [];
  const flush = (): void => {
    if (cur.length === 0) {
      // empty part: dropped
    } else if (cur.length === 1 && cur[0] === DOT) {
      // "." part: dropped
    } else if (cur.length === 2 && cur[0] === DOT && cur[1] === DOT) {
      if (parts.length > 0) parts.pop();
    } else {
      parts.push(cur);
    }
    cur = [];
  };
  for (const c of path) {
    if (c === SLASH) flush();
    else cur.push(c);
  }
  flush();
  const out: bigint[] = [];
  if (parts.length === 0) return [SLASH];
  for (const p of parts) {
    out.push(SLASH);
    for (const c of p) out.push(c);
  }
  return out;
}

export function link_ok(key: bigint[], link: bigint[]): boolean {
  if (link.length < 3 || link[0] !== SLASH || link[1] !== 115n || link[2] !== SLASH) return false;
  let end = 3;
  while (end < link.length && link[end] !== SLASH) end++;
  const tokLen = end - 3;
  if (tokLen !== key.length) return false;
  for (let i = 0; i < tokLen; i++) {
    if (link[3 + i] !== key[i]) return false;
  }
  return true;
}

export function accept_uploads(sizes: bigint[], quota: bigint): bigint[] {
  const out: bigint[] = [];
  let used = 0n;
  for (const s of sizes) {
    if (s >= 1n && used + s <= quota) {
      used += s;
      out.push(1n);
    } else {
      out.push(0n);
    }
  }
  return out;
}
