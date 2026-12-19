type TokKind = 'num' | 'id' | 'kw' | 'sym' | 'bad' | 'eof';
interface Tok { k: TokKind; v: string; pos: number; n: bigint; }

const KEYWORDS = new Set(['SELECT', 'WHERE', 'GROUP', 'BY', 'ORDER', 'ASC', 'DESC', 'LIMIT', 'OFFSET',
  'AND', 'OR', 'NOT', 'COUNT', 'SUM', 'MIN', 'MAX']);

type Expr = { t: 'num'; v: bigint } | { t: 'id'; name: string } | { t: 'neg'; e: Expr }
  | { t: 'bin'; op: string; l: Expr; r: Expr };
type Cond = { t: 'or'; l: Cond; r: Cond } | { t: 'and'; l: Cond; r: Cond } | { t: 'not'; c: Cond }
  | { t: 'cmp'; op: string; l: Expr; r: Expr };
type Item = { t: 'count' } | { t: 'agg'; f: string; e: Expr } | { t: 'expr'; e: Expr };
interface OKey { col: bigint; desc: boolean; }
interface Query { star: boolean; items: Item[]; where: Cond | null; group: string[] | null; order: OKey[];
  limit: bigint | null; offset: bigint | null; }

class ParseErr { constructor(public pos: number) {} }
class Overflow {}

function tokenize(s: string): Tok[] {
  const toks: Tok[] = [];
  let i = 0;
  const n = s.length;
  const isD = (c: string) => c >= '0' && c <= '9';
  const isL = (c: string) => c >= 'a' && c <= 'z';
  const isU = (c: string) => c >= 'A' && c <= 'Z';
  while (i < n) {
    const c = s[i];
    if (c === ' ') { i++; continue; }
    const st = i;
    if (isD(c)) {
      while (i < n && isD(s[i])) i++;
      const v = s.slice(st, i);
      toks.push({ k: 'num', v, pos: st, n: BigInt(v) });
    } else if (isL(c)) {
      while (i < n && isL(s[i])) i++;
      toks.push({ k: 'id', v: s.slice(st, i), pos: st, n: 0n });
    } else if (isU(c)) {
      while (i < n && isU(s[i])) i++;
      const v = s.slice(st, i);
      if (KEYWORDS.has(v)) toks.push({ k: 'kw', v, pos: st, n: 0n });
      else { toks.push({ k: 'bad', v, pos: st, n: 0n }); return toks; }
    } else if (c === '<' && i + 1 < n && (s[i + 1] === '=' || s[i + 1] === '>')) {
      toks.push({ k: 'sym', v: s.slice(i, i + 2), pos: st, n: 0n }); i += 2;
    } else if (c === '>' && i + 1 < n && s[i + 1] === '=') {
      toks.push({ k: 'sym', v: '>=', pos: st, n: 0n }); i += 2;
    } else if (',()*+-=<>'.includes(c)) {
      toks.push({ k: 'sym', v: c, pos: st, n: 0n }); i++;
    } else {
      toks.push({ k: 'bad', v: c, pos: st, n: 0n }); return toks;
    }
  }
  toks.push({ k: 'eof', v: '', pos: n, n: 0n });
  return toks;
}

function parse(toks: Tok[]): Query {
  let i = 0;
  const peek = () => toks[i];
  const fail = (): never => { throw new ParseErr(toks[i].pos); };
  const isSym = (v: string) => toks[i].k === 'sym' && toks[i].v === v;
  const isKw = (v: string) => toks[i].k === 'kw' && toks[i].v === v;
  const eSym = (v: string) => { if (!isSym(v)) fail(); i++; };
  const eKw = (v: string) => { if (!isKw(v)) fail(); i++; };
  const eNum = (): bigint => { if (peek().k !== 'num') fail(); return toks[i++].n; };
  const eId = (): string => { if (peek().k !== 'id') fail(); return toks[i++].v; };

  function factor(): Expr {
    if (isSym('-')) { i++; return { t: 'neg', e: factor() }; }
    if (peek().k === 'num') return { t: 'num', v: toks[i++].n };
    if (peek().k === 'id') return { t: 'id', name: toks[i++].v };
    return fail();
  }
  function term(): Expr {
    let l = factor();
    while (isSym('*')) { i++; l = { t: 'bin', op: '*', l, r: factor() }; }
    return l;
  }
  function expr(): Expr {
    let l = term();
    while (isSym('+') || isSym('-')) { const op = toks[i++].v; l = { t: 'bin', op, l, r: term() }; }
    return l;
  }
  const CMPS = ['=', '<>', '<', '<=', '>', '>='];
  function neg(): Cond {
    if (isKw('NOT')) { i++; return { t: 'not', c: neg() }; }
    if (isSym('(')) { i++; const c = cond(); eSym(')'); return c; }
    const l = expr();
    const t = peek();
    if (!(t.k === 'sym' && CMPS.includes(t.v))) fail();
    i++;
    const r = expr();
    return { t: 'cmp', op: t.v, l, r };
  }
  function conj(): Cond {
    let l = neg();
    while (isKw('AND')) { i++; l = { t: 'and', l, r: neg() }; }
    return l;
  }
  function cond(): Cond {
    let l = conj();
    while (isKw('OR')) { i++; l = { t: 'or', l, r: conj() }; }
    return l;
  }
  function item(): Item {
    if (isKw('COUNT')) { i++; eSym('('); eSym('*'); eSym(')'); return { t: 'count' }; }
    if (isKw('SUM') || isKw('MIN') || isKw('MAX')) {
      const f = toks[i++].v; eSym('('); const e = expr(); eSym(')'); return { t: 'agg', f, e };
    }
    return { t: 'expr', e: expr() };
  }

  const q: Query = { star: false, items: [], where: null, group: null, order: [], limit: null, offset: null };
  eKw('SELECT');
  if (isSym('*')) { i++; q.star = true; }
  else {
    q.items.push(item());
    while (isSym(',')) { i++; q.items.push(item()); }
  }
  if (isKw('WHERE')) { i++; q.where = cond(); }
  if (isKw('GROUP')) {
    i++; eKw('BY');
    q.group = [eId()];
    while (isSym(',')) { i++; q.group.push(eId()); }
  }
  if (isKw('ORDER')) {
    i++; eKw('BY');
    const okey = () => {
      const col = eNum();
      let desc = false;
      if (isKw('ASC')) i++;
      else if (isKw('DESC')) { i++; desc = true; }
      q.order.push({ col, desc });
    };
    okey();
    while (isSym(',')) { i++; okey(); }
  }
  if (isKw('LIMIT')) {
    i++; q.limit = eNum();
    if (isKw('OFFSET')) { i++; q.offset = eNum(); }
  }
  if (peek().k !== 'eof') fail();
  return q;
}

const LIM = 10n ** 18n;
function chk(x: bigint): bigint { if (x > LIM || x < -LIM) throw new Overflow(); return x; }

function evalE(e: Expr, row: bigint[]): bigint {
  switch (e.t) {
    case 'num': return e.v;
    case 'id': return row[e.name.charCodeAt(0) - 97];
    case 'neg': return chk(-evalE(e.e, row));
    case 'bin': {
      const l = evalE(e.l, row), r = evalE(e.r, row);
      if (e.op === '+') return chk(l + r);
      if (e.op === '-') return chk(l - r);
      return chk(l * r);
    }
  }
}

function evalC(c: Cond, row: bigint[]): boolean {
  switch (c.t) {
    case 'or': { const l = evalC(c.l, row), r = evalC(c.r, row); return l || r; }
    case 'and': { const l = evalC(c.l, row), r = evalC(c.r, row); return l && r; }
    case 'not': return !evalC(c.c, row);
    case 'cmp': {
      const l = evalE(c.l, row), r = evalE(c.r, row);
      switch (c.op) {
        case '=': return l === r;
        case '<>': return l !== r;
        case '<': return l < r;
        case '<=': return l <= r;
        case '>': return l > r;
        default: return l >= r;
      }
    }
  }
}

export function sql_query(table: bigint[], q: bigint[]): bigint[] {
  const c = Number(table[0]);
  const nrows = Math.floor((table.length - 1) / c);
  const rows: bigint[][] = [];
  for (let r = 0; r < nrows; r++) rows.push(table.slice(1 + r * c, 1 + (r + 1) * c));
  const s = q.map((x) => String.fromCharCode(Number(x))).join('');
  const toks = tokenize(s);
  let query: Query;
  try { query = parse(toks); }
  catch (e) {
    if (e instanceof ParseErr) return [-1n, BigInt(e.pos)];
    throw e;
  }
  // semantic checks
  const errs: number[] = [];
  for (const t of toks) {
    if (t.k === 'id' && !(t.v.length === 1 && t.v.charCodeAt(0) - 97 < c)) errs.push(1);
    if (t.k === 'num' && t.n > 1000000n) errs.push(4);
  }
  const aggregate = query.group !== null || query.items.some((it) => it.t !== 'expr');
  if (aggregate) {
    if (query.star) errs.push(2);
    const g = query.group ?? [];
    for (const it of query.items) {
      if (it.t === 'expr' && !(it.e.t === 'id' && g.includes(it.e.name))) errs.push(2);
    }
  }
  const k = query.star ? c : query.items.length;
  for (const o of query.order) if (o.col === 0n || o.col > BigInt(k)) errs.push(3);
  if (errs.length > 0) return [-2n, BigInt(Math.min(...errs))];

  let result: bigint[][];
  try {
    const kept = query.where ? rows.filter((r) => evalC(query.where as Cond, r)) : rows.slice();
    if (!aggregate) {
      result = query.star ? kept : kept.map((r) => query.items.map((it) => evalE((it as { e: Expr }).e, r)));
    } else {
      const groups: bigint[][][] = [];
      if (query.group === null) groups.push(kept);
      else {
        const idx = query.group.map((nm) => nm.charCodeAt(0) - 97);
        const map = new Map<string, bigint[][]>();
        for (const r of kept) {
          const key = idx.map((j) => r[j].toString()).join(',');
          let g = map.get(key);
          if (!g) { g = []; map.set(key, g); groups.push(g); }
          g.push(r);
        }
      }
      result = groups.map((g) => query.items.map((it): bigint => {
        if (it.t === 'count') return BigInt(g.length);
        if (it.t === 'expr') return evalE(it.e, g[0]);
        if (it.f === 'SUM') {
          let tot = 0n;
          for (const r of g) tot = chk(tot + evalE(it.e, r));
          return tot;
        }
        let best: bigint | null = null;
        for (const r of g) {
          const v = evalE(it.e, r);
          if (best === null || (it.f === 'MIN' ? v < best : v > best)) best = v;
        }
        return best ?? 0n;
      }));
    }
  } catch (e) {
    if (e instanceof Overflow) return [-3n];
    throw e;
  }
  if (query.order.length > 0) {
    const ord = query.order;
    result = result.map((r, ix) => ({ r, ix })).sort((x, y) => {
      for (const o of ord) {
        const j = Number(o.col) - 1;
        const a = x.r[j], b = y.r[j];
        if (a !== b) return (a < b ? -1 : 1) * (o.desc ? -1 : 1);
      }
      return x.ix - y.ix;
    }).map((z) => z.r);
  }
  if (query.offset !== null) {
    const off = query.offset > BigInt(result.length) ? result.length : Number(query.offset);
    result = result.slice(off);
  }
  if (query.limit !== null) {
    const lim = query.limit > BigInt(result.length) ? result.length : Number(query.limit);
    result = result.slice(0, lim);
  }
  const out: bigint[] = [BigInt(k), BigInt(result.length)];
  for (const r of result) out.push(...r);
  return out;
}
