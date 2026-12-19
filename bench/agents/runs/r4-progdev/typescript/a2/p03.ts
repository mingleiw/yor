type Tok = { k: string; v: string; pos: number };
class PErr {
  constructor(public pos: number) {}
}
class Ovf {}

const KW = new Set([
  "SELECT", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT", "OFFSET",
  "AND", "OR", "NOT", "COUNT", "SUM", "MIN", "MAX",
]);

type Expr =
  | { t: "num"; v: bigint }
  | { t: "id"; name: string }
  | { t: "neg"; e: Expr }
  | { t: "bin"; op: string; l: Expr; r: Expr };
type Cond =
  | { t: "or"; l: Cond; r: Cond }
  | { t: "and"; l: Cond; r: Cond }
  | { t: "not"; c: Cond }
  | { t: "cmp"; op: string; l: Expr; r: Expr };
type Item = { t: "count" } | { t: "agg"; f: string; e: Expr } | { t: "expr"; e: Expr };

function tokenize(s: number[]): Tok[] {
  const toks: Tok[] = [];
  const n = s.length;
  let i = 0;
  const isD = (c: number) => c >= 48 && c <= 57;
  const isL = (c: number) => c >= 97 && c <= 122;
  const isU = (c: number) => c >= 65 && c <= 90;
  const str = (a: number, b: number) => String.fromCharCode(...s.slice(a, b));
  while (i < n) {
    const ch = s[i];
    if (ch === 32) { i++; continue; }
    if (isD(ch)) {
      let j = i; while (j < n && isD(s[j])) j++;
      toks.push({ k: "num", v: str(i, j), pos: i }); i = j; continue;
    }
    if (isL(ch)) {
      let j = i; while (j < n && isL(s[j])) j++;
      toks.push({ k: "id", v: str(i, j), pos: i }); i = j; continue;
    }
    if (isU(ch)) {
      let j = i; while (j < n && isU(s[j])) j++;
      const w = str(i, j);
      if (KW.has(w)) { toks.push({ k: "kw", v: w, pos: i }); i = j; continue; }
      toks.push({ k: "bad", v: w, pos: i }); break;
    }
    if (ch === 60) { // <
      if (i + 1 < n && s[i + 1] === 61) { toks.push({ k: "sym", v: "<=", pos: i }); i += 2; continue; }
      if (i + 1 < n && s[i + 1] === 62) { toks.push({ k: "sym", v: "<>", pos: i }); i += 2; continue; }
      toks.push({ k: "sym", v: "<", pos: i }); i++; continue;
    }
    if (ch === 62) { // >
      if (i + 1 < n && s[i + 1] === 61) { toks.push({ k: "sym", v: ">=", pos: i }); i += 2; continue; }
      toks.push({ k: "sym", v: ">", pos: i }); i++; continue;
    }
    if (ch === 44 || ch === 40 || ch === 41 || ch === 42 || ch === 43 || ch === 45 || ch === 61) {
      toks.push({ k: "sym", v: String.fromCharCode(ch), pos: i }); i++; continue;
    }
    toks.push({ k: "bad", v: String.fromCharCode(ch), pos: i });
    break;
  }
  return toks;
}

const LIM = 10n ** 18n;
function chk(x: bigint): bigint {
  if (x > LIM || x < -LIM) throw new Ovf();
  return x;
}

export function sql_query(table: bigint[], q: bigint[]): bigint[] {
  const s = q.map((x) => Number(x));
  const toks = tokenize(s);
  let pi = 0;
  const numbers: bigint[] = [];
  const idents: string[] = [];
  const peek = (): Tok | undefined => toks[pi];
  const fail = (): never => {
    const t = peek();
    throw new PErr(t === undefined ? s.length : t.pos);
  };
  const is = (k: string, v?: string): boolean => {
    const t = peek();
    return t !== undefined && t.k === k && (v === undefined || t.v === v);
  };
  const expect = (k: string, v?: string): Tok => {
    if (!is(k, v)) fail();
    return toks[pi++];
  };
  const number = (): bigint => {
    const t = expect("num");
    const v = BigInt(t.v);
    numbers.push(v);
    return v;
  };
  const ident = (): string => {
    const t = expect("id");
    idents.push(t.v);
    return t.v;
  };
  const factor = (): Expr => {
    if (is("sym", "-")) { pi++; return { t: "neg", e: factor() }; }
    if (is("num")) return { t: "num", v: number() };
    if (is("id")) return { t: "id", name: ident() };
    return fail();
  };
  const term = (): Expr => {
    let e = factor();
    while (is("sym", "*")) { pi++; e = { t: "bin", op: "*", l: e, r: factor() }; }
    return e;
  };
  const expr = (): Expr => {
    let e = term();
    while (is("sym", "+") || is("sym", "-")) {
      const op = toks[pi++].v;
      e = { t: "bin", op, l: e, r: term() };
    }
    return e;
  };
  const CMP = new Set(["=", "<>", "<", "<=", ">", ">="]);
  const neg = (): Cond => {
    if (is("kw", "NOT")) { pi++; return { t: "not", c: neg() }; }
    if (is("sym", "(")) {
      pi++;
      const c = cond();
      expect("sym", ")");
      return c;
    }
    const l = expr();
    const t = peek();
    if (t === undefined || t.k !== "sym" || !CMP.has(t.v)) fail();
    pi++;
    const r = expr();
    return { t: "cmp", op: (t as Tok).v, l, r };
  };
  const conj = (): Cond => {
    let c = neg();
    while (is("kw", "AND")) { pi++; c = { t: "and", l: c, r: neg() }; }
    return c;
  };
  const cond = (): Cond => {
    let c = conj();
    while (is("kw", "OR")) { pi++; c = { t: "or", l: c, r: conj() }; }
    return c;
  };
  const item = (): Item => {
    if (is("kw", "COUNT")) {
      pi++; expect("sym", "("); expect("sym", "*"); expect("sym", ")");
      return { t: "count" };
    }
    if (is("kw", "SUM") || is("kw", "MIN") || is("kw", "MAX")) {
      const f = toks[pi++].v;
      expect("sym", "(");
      const e = expr();
      expect("sym", ")");
      return { t: "agg", f, e };
    }
    return { t: "expr", e: expr() };
  };

  let star = false;
  const items: Item[] = [];
  let where: Cond | undefined;
  let group: string[] | undefined;
  let order: { n: bigint; desc: boolean }[] | undefined;
  let limit: bigint | undefined;
  let offset: bigint | undefined;
  try {
    expect("kw", "SELECT");
    if (is("sym", "*")) { pi++; star = true; }
    else {
      items.push(item());
      while (is("sym", ",")) { pi++; items.push(item()); }
    }
    if (is("kw", "WHERE")) { pi++; where = cond(); }
    if (is("kw", "GROUP")) {
      pi++; expect("kw", "BY");
      group = [ident()];
      while (is("sym", ",")) { pi++; group.push(ident()); }
    }
    if (is("kw", "ORDER")) {
      pi++; expect("kw", "BY");
      order = [];
      for (;;) {
        const n = number();
        let desc = false;
        if (is("kw", "ASC")) pi++;
        else if (is("kw", "DESC")) { pi++; desc = true; }
        order.push({ n, desc });
        if (is("sym", ",")) { pi++; continue; }
        break;
      }
    }
    if (is("kw", "LIMIT")) {
      pi++; limit = number();
      if (is("kw", "OFFSET")) { pi++; offset = number(); }
    }
    if (peek() !== undefined) fail();
  } catch (e) {
    if (e instanceof PErr) return [-1n, BigInt(e.pos)];
    throw e;
  }

  // semantic checks
  const c = Number(table[0]);
  const cols = new Map<string, number>();
  for (let j = 0; j < c; j++) cols.set(String.fromCharCode(97 + j), j);
  const e1 = idents.some((x) => !cols.has(x));
  const aggregate = group !== undefined || items.some((it) => it.t !== "expr");
  let e2 = false;
  if (aggregate) {
    if (star) e2 = true;
    for (const it of items) {
      if (it.t === "expr") {
        if (!(it.e.t === "id" && group !== undefined && group.includes(it.e.name))) e2 = true;
      }
    }
  }
  const k = star ? c : items.length;
  const e3 = order !== undefined && order.some((o) => o.n === 0n || o.n > BigInt(k));
  const e4 = numbers.some((x) => x > 1000000n);
  if (e1) return [-2n, 1n];
  if (e2) return [-2n, 2n];
  if (e3) return [-2n, 3n];
  if (e4) return [-2n, 4n];

  const nrows = c > 0 ? Math.floor((table.length - 1) / c) : 0;
  const rows: bigint[][] = [];
  for (let r = 0; r < nrows; r++) rows.push(table.slice(1 + r * c, 1 + (r + 1) * c));

  const ev = (e: Expr, row: bigint[]): bigint => {
    switch (e.t) {
      case "num": return e.v;
      case "id": return row[cols.get(e.name) as number];
      case "neg": return chk(-ev(e.e, row));
      case "bin": {
        const a = ev(e.l, row);
        const b = ev(e.r, row);
        if (e.op === "+") return chk(a + b);
        if (e.op === "-") return chk(a - b);
        return chk(a * b);
      }
    }
  };
  const evc = (cd: Cond, row: bigint[]): boolean => {
    switch (cd.t) {
      case "or": { const a = evc(cd.l, row); const b = evc(cd.r, row); return a || b; }
      case "and": { const a = evc(cd.l, row); const b = evc(cd.r, row); return a && b; }
      case "not": return !evc(cd.c, row);
      case "cmp": {
        const a = ev(cd.l, row);
        const b = ev(cd.r, row);
        switch (cd.op) {
          case "=": return a === b;
          case "<>": return a !== b;
          case "<": return a < b;
          case "<=": return a <= b;
          case ">": return a > b;
          default: return a >= b;
        }
      }
    }
  };

  let result: bigint[][] = [];
  try {
    const kept: bigint[][] = [];
    for (const row of rows) {
      if (where === undefined || evc(where, row)) kept.push(row);
    }
    if (!aggregate) {
      for (const row of kept) {
        if (star) result.push(row.slice());
        else result.push(items.map((it) => ev((it as { t: "expr"; e: Expr }).e, row)));
      }
    } else {
      const groups: bigint[][][] = [];
      if (group !== undefined) {
        const gi = group.map((g) => cols.get(g) as number);
        const m = new Map<string, bigint[][]>();
        for (const row of kept) {
          const key = gi.map((j) => row[j].toString()).join(",");
          let g = m.get(key);
          if (g === undefined) { g = []; m.set(key, g); groups.push(g); }
          g.push(row);
        }
      } else {
        groups.push(kept);
      }
      for (const g of groups) {
        const out: bigint[] = [];
        for (const it of items) {
          if (it.t === "count") out.push(BigInt(g.length));
          else if (it.t === "agg") {
            const vals = g.map((row) => ev(it.e, row));
            if (it.f === "SUM") {
              let tot = 0n;
              for (const v of vals) tot = chk(tot + v);
              out.push(tot);
            } else if (vals.length === 0) out.push(0n);
            else {
              let best = vals[0];
              for (const v of vals) {
                if (it.f === "MIN" ? v < best : v > best) best = v;
              }
              out.push(best);
            }
          } else {
            out.push(g[0][cols.get((it.e as { t: "id"; name: string }).name) as number]);
          }
        }
        result.push(out);
      }
    }
  } catch (e) {
    if (e instanceof Ovf) return [-3n];
    throw e;
  }

  if (order !== undefined) {
    const ord = order;
    result.sort((x, y) => {
      for (const o of ord) {
        const j = Number(o.n) - 1;
        if (x[j] !== y[j]) {
          const lt = x[j] < y[j];
          return (lt ? -1 : 1) * (o.desc ? -1 : 1);
        }
      }
      return 0;
    });
  }
  const off = offset === undefined ? 0 : Number(offset);
  result = result.slice(off);
  if (limit !== undefined) result = result.slice(0, Number(limit));
  const outArr: bigint[] = [BigInt(k), BigInt(result.length)];
  for (const r of result) for (const v of r) outArr.push(v);
  return outArr;
}
