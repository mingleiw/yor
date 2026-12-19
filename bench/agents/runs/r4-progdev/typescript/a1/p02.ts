type Tok = { k: 'num' | 'word' | 'sym'; s: string };
type Expr =
  | { t: 'n'; v: bigint }
  | { t: 'c'; c: number }
  | { t: 'neg'; e: Expr }
  | { t: 'bin'; op: string; a: Expr; b: Expr }
  | { t: 'agg'; f: string; items: Item[] }
  | { t: 'if'; c: Expr; a: Expr; b: Expr };
type Item = { t: 'range'; cells: number[] } | { t: 'expr'; e: Expr };
type Val = { e: number; v: bigint };

const LIM = 10n ** 15n;

function trimSp(s: string): string {
  let a = 0;
  let b = s.length;
  while (a < b && s[a] === ' ') a++;
  while (b > a && s[b - 1] === ' ') b--;
  return s.slice(a, b);
}
function isCell(s: string): boolean { return /^[A-F][1-6]$/.test(s); }
function cellIdx(s: string): number { return (s.charCodeAt(1) - 49) * 6 + (s.charCodeAt(0) - 65); }

class Bad extends Error {}

function tokenize(s: string): Tok[] {
  const toks: Tok[] = [];
  let i = 0;
  while (i < s.length) {
    const ch = s[i];
    if (ch === ' ') { i++; continue; }
    if (ch >= '0' && ch <= '9') {
      let j = i;
      while (j < s.length && s[j] >= '0' && s[j] <= '9') j++;
      if (j - i > 15) throw new Bad();
      toks.push({ k: 'num', s: s.slice(i, j) });
      i = j;
      continue;
    }
    if (ch >= 'A' && ch <= 'Z') {
      let j = i;
      while (j < s.length && ((s[j] >= 'A' && s[j] <= 'Z') || (s[j] >= '0' && s[j] <= '9'))) j++;
      const w = s.slice(i, j);
      if (!isCell(w) && w !== 'SUM' && w !== 'MIN' && w !== 'MAX' && w !== 'IF') throw new Bad();
      toks.push({ k: 'word', s: w });
      i = j;
      continue;
    }
    if ('+-*/(),:'.indexOf(ch) >= 0) { toks.push({ k: 'sym', s: ch }); i++; continue; }
    throw new Bad();
  }
  return toks;
}

function parse(toks: Tok[]): Expr {
  let p = 0;
  const peek = (): Tok | undefined => toks[p];
  const isSym = (s: string): boolean => { const t = toks[p]; return t !== undefined && t.k === 'sym' && t.s === s; };
  const expect = (s: string): void => { if (!isSym(s)) throw new Bad(); p++; };
  function expr(): Expr {
    let a = term();
    while (isSym('+') || isSym('-')) { const op = toks[p].s; p++; a = { t: 'bin', op, a, b: term() }; }
    return a;
  }
  function term(): Expr {
    let a = unary();
    while (isSym('*') || isSym('/')) { const op = toks[p].s; p++; a = { t: 'bin', op, a, b: unary() }; }
    return a;
  }
  function unary(): Expr {
    if (isSym('-')) { p++; return { t: 'neg', e: unary() }; }
    return primary();
  }
  function primary(): Expr {
    const t = peek();
    if (t === undefined) throw new Bad();
    if (t.k === 'num') { p++; return { t: 'n', v: BigInt(t.s) }; }
    if (t.k === 'word') {
      if (isCell(t.s)) { p++; return { t: 'c', c: cellIdx(t.s) }; }
      p++;
      expect('(');
      if (t.s === 'IF') {
        const c = expr(); expect(',');
        const a = expr(); expect(',');
        const b = expr(); expect(')');
        return { t: 'if', c, a, b };
      }
      const items: Item[] = [item()];
      while (isSym(',')) { p++; items.push(item()); }
      expect(')');
      return { t: 'agg', f: t.s, items };
    }
    if (isSym('(')) { p++; const e = expr(); expect(')'); return e; }
    throw new Bad();
  }
  function item(): Item {
    const t = toks[p];
    const n = toks[p + 1];
    if (t !== undefined && t.k === 'word' && isCell(t.s) && n !== undefined && n.k === 'sym' && n.s === ':') {
      const q = toks[p + 2];
      if (q === undefined || q.k !== 'word' || !isCell(q.s)) throw new Bad();
      p += 3;
      const c1 = cellIdx(t.s);
      const c2 = cellIdx(q.s);
      const r1 = Math.min(Math.floor(c1 / 6), Math.floor(c2 / 6));
      const r2 = Math.max(Math.floor(c1 / 6), Math.floor(c2 / 6));
      const k1 = Math.min(c1 % 6, c2 % 6);
      const k2 = Math.max(c1 % 6, c2 % 6);
      const cells: number[] = [];
      for (let r = r1; r <= r2; r++) for (let k = k1; k <= k2; k++) cells.push(r * 6 + k);
      return { t: 'range', cells };
    }
    return { t: 'expr', e: expr() };
  }
  const e = expr();
  if (p !== toks.length) throw new Bad();
  return e;
}

function collectRefs(e: Expr, out: Set<number>): void {
  switch (e.t) {
    case 'n': return;
    case 'c': out.add(e.c); return;
    case 'neg': collectRefs(e.e, out); return;
    case 'bin': collectRefs(e.a, out); collectRefs(e.b, out); return;
    case 'if': collectRefs(e.c, out); collectRefs(e.a, out); collectRefs(e.b, out); return;
    case 'agg':
      for (const it of e.items) {
        if (it.t === 'range') for (const c of it.cells) out.add(c);
        else collectRefs(it.e, out);
      }
      return;
  }
}

function floorDiv(a: bigint, b: bigint): bigint {
  const q = a / b;
  if (a % b !== 0n && ((a < 0n) !== (b < 0n))) return q - 1n;
  return q;
}

function rng(v: bigint): Val { return v < -LIM || v > LIM ? { e: 3, v: 0n } : { e: 0, v }; }

export function spreadsheet(src: bigint[]): bigint[] {
  let text = '';
  for (const c of src) text += String.fromCharCode(Number(c));
  const lines = text.split('\n');
  const exprs: (Expr | null)[] = new Array(36).fill(null);
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i];
    if (trimSp(ln).length === 0) continue;
    const L = BigInt(i + 1);
    const eq = ln.indexOf('=');
    if (eq < 0) return [-1n, L, 1n];
    const name = trimSp(ln.slice(0, eq));
    if (!isCell(name)) return [-1n, L, 1n];
    const idx = cellIdx(name);
    if (exprs[idx] !== null) return [-1n, L, 2n];
    try {
      exprs[idx] = parse(tokenize(ln.slice(eq + 1)));
    } catch (err) {
      if (err instanceof Bad) return [-1n, L, 3n];
      throw err;
    }
  }

  const refs: number[][] = [];
  for (let c = 0; c < 36; c++) {
    const s = new Set<number>();
    const e = exprs[c];
    if (e !== null) collectRefs(e, s);
    refs.push([...s].filter((x) => exprs[x] !== null));
  }
  const inCycle: boolean[] = new Array(36).fill(false);
  for (let c = 0; c < 36; c++) {
    if (exprs[c] === null) continue;
    const vis = new Set<number>();
    const stack = [...refs[c]];
    while (stack.length > 0) {
      const x = stack.pop() as number;
      if (x === c) { inCycle[c] = true; break; }
      if (vis.has(x)) continue;
      vis.add(x);
      for (const y of refs[x]) stack.push(y);
    }
  }

  const memo: (Val | null)[] = new Array(36).fill(null);
  function cellVal(c: number): Val {
    const e = exprs[c];
    if (e === null) return { e: 0, v: 0n };
    if (inCycle[c]) return { e: 1, v: 0n };
    const m = memo[c];
    if (m !== null) return m;
    const v = ev(e);
    memo[c] = v;
    return v;
  }
  function ev(e: Expr): Val {
    switch (e.t) {
      case 'n': return { e: 0, v: e.v };
      case 'c': return cellVal(e.c);
      case 'neg': { const u = ev(e.e); return u.e !== 0 ? u : { e: 0, v: -u.v }; }
      case 'bin': {
        const a = ev(e.a);
        const b = ev(e.b);
        if (a.e !== 0) return a;
        if (b.e !== 0) return b;
        if (e.op === '+') return rng(a.v + b.v);
        if (e.op === '-') return rng(a.v - b.v);
        if (e.op === '*') return rng(a.v * b.v);
        if (b.v === 0n) return { e: 2, v: 0n };
        return rng(floorDiv(a.v, b.v));
      }
      case 'if': {
        const c = ev(e.c);
        if (c.e !== 0) return c;
        return c.v !== 0n ? ev(e.a) : ev(e.b);
      }
      case 'agg': {
        const vals: Val[] = [];
        for (const it of e.items) {
          if (it.t === 'range') for (const c of it.cells) vals.push(cellVal(c));
          else vals.push(ev(it.e));
        }
        for (const v of vals) if (v.e !== 0) return v;
        let acc = vals[0].v;
        for (let i = 1; i < vals.length; i++) {
          const x = vals[i].v;
          if (e.f === 'SUM') acc += x;
          else if (e.f === 'MIN') { if (x < acc) acc = x; }
          else if (x > acc) acc = x;
        }
        return e.f === 'SUM' ? rng(acc) : { e: 0, v: acc };
      }
    }
  }

  const res: bigint[] = [];
  for (let c = 0; c < 36; c++) {
    if (exprs[c] === null) { res.push(0n, 0n); continue; }
    const v = cellVal(c);
    if (v.e === 0) res.push(1n, v.v); else res.push(2n, BigInt(v.e));
  }
  return res;
}
