function pathChar(c: bigint): boolean {
  return c >= 33n && c <= 126n;
}

// "/" (47) and backslash (92, sent by Windows clients) both separate path parts.
function pathSep(c: bigint): boolean {
  return c === 47n || c === 92n;
}

function keyChar(c: bigint): boolean {
  return (c >= 48n && c <= 57n) || (c >= 65n && c <= 90n) || (c >= 97n && c <= 122n);
}

export function normalize_path(path: bigint[]): bigint[] {
  if (path.length === 0) throw new Error("the path is empty");
  for (const c of path) {
    if (!pathChar(c)) throw new Error("a path may only hold printable ASCII characters other than space");
  }
  const stack: bigint[][] = [];
  const n = path.length;
  let i = 0;
  while (i < n) {
    if (pathSep(path[i])) {
      i++;
      continue;
    }
    let j = i;
    while (j < n && !pathSep(path[j])) j++;
    const len = j - i;
    if (len === 1 && path[i] === 46n) {
      // "." stays where it is
    } else if (len === 2 && path[i] === 46n && path[i + 1] === 46n) {
      stack.pop();
    } else {
      stack.push(path.slice(i, j));
    }
    i = j;
  }
  const out: bigint[] = [];
  for (const s of stack) {
    out.push(47n);
    for (const c of s) out.push(c);
  }
  return out.length > 0 ? out : [47n];
}

export function link_ok(key: bigint[], link: bigint[]): boolean {
  if (key.length === 0) throw new Error("the share key is empty");
  let bad = 0;
  for (const c of key) bad |= keyChar(c) ? 0 : 1;
  if (bad !== 0) throw new Error("the share key holds a character that is not a letter or digit");
  const n = link.length;
  if (n < 3 || link[0] !== 47n || link[1] !== 115n || link[2] !== 47n) return false;
  let e = 3;
  while (e < n && link[e] !== 47n) e++;
  const sl = e - 3;
  let diff = sl === key.length ? 0n : 1n;
  for (let i = 0; i < key.length; i++) {
    const b = i < sl ? link[3 + i] : -1n;
    diff |= key[i] ^ b;
  }
  return diff === 0n;
}

export function accept_uploads(sizes: bigint[], quota: bigint): bigint[] {
  let used = 0n;
  const out: bigint[] = [];
  for (const s of sizes) {
    if (s >= 1n && used + s <= quota) {
      out.push(1n);
      used += s;
    } else {
      out.push(0n);
    }
  }
  return out;
}
