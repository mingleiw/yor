type Node =
  | { t: "set"; mem: boolean[]; memo: Map<number, number> }
  | { t: "cat"; parts: Node[]; memo: Map<number, number> }
  | { t: "alt"; opts: Node[]; memo: Map<number, number> }
  | { t: "rep"; child: Node; min: number; max: number; memo: Map<number, number> }; // max -1 = infinite

class Invalid extends Error {}

function isDigit(c: number): boolean {
  return c >= 48 && c <= 57;
}

function parse(p: number[]): Node {
  let i = 0;
  const n = p.length;
  const fail = (): never => {
    throw new Invalid();
  };
  const QUANT = new Set([42, 43, 63, 123]); // * + ? {
  const single = (c: number): Node => {
    const mem = new Array<boolean>(128).fill(false);
    mem[c] = true;
    return { t: "set", mem, memo: new Map() };
  };
  function parseAlt(): Node {
    const opts: Node[] = [parseSeq()];
    while (i < n && p[i] === 124) {
      i++;
      opts.push(parseSeq());
    }
    return opts.length === 1 ? opts[0] : { t: "alt", opts, memo: new Map() };
  }
  function parseSeq(): Node {
    const parts: Node[] = [];
    while (i < n && p[i] !== 124 && p[i] !== 41) {
      if (QUANT.has(p[i])) fail();
      let atom = parseAtom();
      if (i < n && QUANT.has(p[i])) atom = parseQuant(atom);
      parts.push(atom);
    }
    return parts.length === 1 ? parts[0] : { t: "cat", parts, memo: new Map() };
  }
  function readNum(): number {
    if (!(i < n && isDigit(p[i]))) fail();
    let v = p[i] - 48;
    i++;
    if (i < n && isDigit(p[i])) {
      v = v * 10 + (p[i] - 48);
      i++;
    }
    return v;
  }
  function parseQuant(atom: Node): Node {
    const c = p[i];
    i++;
    if (c === 42) return { t: "rep", child: atom, min: 0, max: -1, memo: new Map() };
    if (c === 43) return { t: "rep", child: atom, min: 1, max: -1, memo: new Map() };
    if (c === 63) return { t: "rep", child: atom, min: 0, max: 1, memo: new Map() };
    // '{'
    const m = readNum();
    let mx: number;
    if (i < n && p[i] === 125) {
      i++;
      mx = m;
    } else if (i < n && p[i] === 44) {
      i++;
      if (i < n && p[i] === 125) {
        i++;
        mx = -1;
      } else {
        mx = readNum();
        if (!(i < n && p[i] === 125)) fail();
        i++;
      }
    } else {
      return fail();
    }
    if (m > 20) fail();
    if (mx !== -1 && (mx > 20 || m > mx)) fail();
    return { t: "rep", child: atom, min: m, max: mx, memo: new Map() };
  }
  function parseAtom(): Node {
    const c = p[i];
    if (c === 40) {
      i++;
      const inner = parseAlt();
      if (!(i < n && p[i] === 41)) fail();
      i++;
      return inner;
    }
    if (c === 46) {
      i++;
      return { t: "set", mem: new Array<boolean>(128).fill(true), memo: new Map() };
    }
    if (c === 91) return parseClass();
    if (c === 92) {
      if (i + 1 >= n) fail();
      i += 2;
      return single(p[i - 1]);
    }
    // c is not ( ) | [ . \ * + ? { here (those handled by caller or above)
    i++;
    return single(c);
  }
  function readElem(): number {
    if (i >= n) fail();
    if (p[i] === 92) {
      if (i + 1 >= n) fail();
      i += 2;
      return p[i - 1];
    }
    i++;
    return p[i - 1];
  }
  function parseClass(): Node {
    i++; // '['
    let neg = false;
    if (i < n && p[i] === 94) {
      neg = true;
      i++;
    }
    const mem = new Array<boolean>(128).fill(false);
    let first = true;
    for (;;) {
      if (i >= n) fail();
      if (p[i] === 93 && !first) {
        i++;
        break;
      }
      first = false;
      const x = readElem();
      if (i + 1 < n && p[i] === 45 && p[i + 1] !== 93) {
        i++; // '-'
        const y = readElem();
        if (x > y) fail();
        for (let k = x; k <= y; k++) mem[k] = true;
      } else {
        mem[x] = true;
      }
    }
    if (neg) for (let k = 0; k < 128; k++) mem[k] = !mem[k];
    return { t: "set", mem, memo: new Map() };
  }
  const root = parseAlt();
  if (i !== n) fail(); // stray ')'
  return root;
}

function run(node: Node, start: number, text: number[]): number {
  if (start === 0) return 0;
  const cached = node.memo.get(start);
  if (cached !== undefined) return cached;
  let res = 0;
  const L = text.length;
  switch (node.t) {
    case "set":
      for (let k = 0; k < L; k++) {
        if ((start >> k) & 1 && node.mem[text[k]]) res |= 1 << (k + 1);
      }
      break;
    case "cat": {
      let cur = start;
      for (const part of node.parts) {
        cur = run(part, cur, text);
        if (cur === 0) break;
      }
      res = cur;
      break;
    }
    case "alt":
      for (const o of node.opts) res |= run(o, start, text);
      break;
    case "rep": {
      let cur = start;
      for (let k = 0; k < node.min && cur !== 0; k++) cur = run(node.child, cur, text);
      let acc = cur;
      if (node.max === -1) {
        for (;;) {
          const nxt = acc | run(node.child, acc, text);
          if (nxt === acc) break;
          acc = nxt;
        }
      } else {
        for (let k = node.min; k < node.max && cur !== 0; k++) {
          cur = run(node.child, cur, text);
          acc |= cur;
        }
      }
      res = acc;
      break;
    }
  }
  node.memo.set(start, res);
  return res;
}

export function regex_match(pat: bigint[], text: bigint[]): bigint {
  const p = pat.map(Number);
  const t = text.map(Number);
  for (const c of p) if (c < 0 || c > 127) return -1n; // out of spec; defensive
  if (t.some((c) => c < 0 || c > 127)) return 0n;
  let root: Node;
  try {
    root = parse(p);
  } catch (e) {
    if (e instanceof Invalid) return -1n;
    throw e;
  }
  const out = run(root, 1, t);
  return (out >> t.length) & 1 ? 1n : 0n;
}
