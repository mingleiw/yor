type Tok =
  | { t: "num"; v: bigint }
  | { t: "cell"; v: number }
  | { t: "fn"; v: string }
  | { t: "sym"; v: string };

type Expr =
  | { k: "n"; v: bigint }
  | { k: "c"; i: number }
  | { k: "neg"; e: Expr }
  | { k: "bin"; op: string; a: Expr; b: Expr }
  | { k: "f"; f: string; items: Item[] }
  | { k: "if"; c: Expr; a: Expr; b: Expr };

type Item = { k: "range"; cells: number[] } | { k: "e"; e: Expr };

type Val = { err: number; v: bigint };

const LIM = 10n ** 15n;
const CELL_RE = /^[A-F][1-6]$/;

function trimSp(s: string): string {
  let a = 0;
  let b = s.length;
  while (a < b && s[a] === " ") a++;
  while (b > a && s[b - 1] === " ") b--;
  return s.slice(a, b);
}

function cellIndex(name: string): number {
  return (name.charCodeAt(1) - 49) * 6 + (name.charCodeAt(0) - 65);
}

const isDigit = (c: string): boolean => c >= "0" && c <= "9";
const isUpper = (c: string): boolean => c >= "A" && c <= "Z";

function tokenize(s: string): Tok[] | null {
  const out: Tok[] = [];
  let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (c === " ") { i++; continue; }
    if (isDigit(c)) {
      let j = i;
      while (j < s.length && isDigit(s[j])) j++;
      if (j - i > 15) return null;
      out.push({ t: "num", v: BigInt(s.slice(i, j)) });
      i = j;
      continue;
    }
    if (isUpper(c)) {
      let j = i;
      while (j < s.length && (isUpper(s[j]) || isDigit(s[j]))) j++;
      const w = s.slice(i, j);
      if (CELL_RE.test(w)) out.push({ t: "cell", v: cellIndex(w) });
      else if (w === "SUM" || w === "MIN" || w === "MAX" || w === "IF") out.push({ t: "fn", v: w });
      else return null;
      i = j;
      continue;
    }
    if ("+-*/(),:".includes(c)) { out.push({ t: "sym", v: c }); i++; continue; }
    return null;
  }
  return out;
}

class ParseError extends Error {}

class Parser {
  pos = 0;
  constructor(private toks: Tok[]) {}
  peekSym(s: string, off = 0): boolean {
    const t = this.toks[this.pos + off];
    return t !== undefined && t.t === "sym" && t.v === s;
  }
  expect(s: string): void {
    if (!this.peekSym(s)) throw new ParseError();
    this.pos++;
  }
  expr(): Expr {
    let a = this.term();
    while (this.peekSym("+") || this.peekSym("-")) {
      const op = (this.toks[this.pos] as { v: string }).v;
      this.pos++;
      a = { k: "bin", op, a, b: this.term() };
    }
    return a;
  }
  term(): Expr {
    let a = this.unary();
    while (this.peekSym("*") || this.peekSym("/")) {
      const op = (this.toks[this.pos] as { v: string }).v;
      this.pos++;
      a = { k: "bin", op, a, b: this.unary() };
    }
    return a;
  }
  unary(): Expr {
    if (this.peekSym("-")) {
      this.pos++;
      return { k: "neg", e: this.unary() };
    }
    return this.primary();
  }
  primary(): Expr {
    const t = this.toks[this.pos];
    if (t === undefined) throw new ParseError();
    if (t.t === "num") { this.pos++; return { k: "n", v: t.v }; }
    if (t.t === "cell") { this.pos++; return { k: "c", i: t.v }; }
    if (t.t === "sym") {
      if (t.v !== "(") throw new ParseError();
      this.pos++;
      const e = this.expr();
      this.expect(")");
      return e;
    }
    // function word
    this.pos++;
    this.expect("(");
    if (t.v === "IF") {
      const c = this.expr();
      this.expect(",");
      const a = this.expr();
      this.expect(",");
      const b = this.expr();
      this.expect(")");
      return { k: "if", c, a, b };
    }
    const items: Item[] = [this.item()];
    while (this.peekSym(",")) {
      this.pos++;
      items.push(this.item());
    }
    this.expect(")");
    return { k: "f", f: t.v, items };
  }
  item(): Item {
    const t = this.toks[this.pos];
    if (t !== undefined && t.t === "cell" && this.peekSym(":", 1)) {
      this.pos += 2;
      const u = this.toks[this.pos];
      if (u === undefined || u.t !== "cell") throw new ParseError();
      this.pos++;
      const r1 = Math.floor(t.v / 6), c1 = t.v % 6;
      const r2 = Math.floor(u.v / 6), c2 = u.v % 6;
      const cells: number[] = [];
      for (let r = Math.min(r1, r2); r <= Math.max(r1, r2); r++) {
        for (let c = Math.min(c1, c2); c <= Math.max(c1, c2); c++) cells.push(r * 6 + c);
      }
      return { k: "range", cells };
    }
    return { k: "e", e: this.expr() };
  }
}

function parseExpr(s: string): Expr | null {
  const toks = tokenize(s);
  if (toks === null) return null;
  const p = new Parser(toks);
  try {
    const e = p.expr();
    if (p.pos !== toks.length) return null;
    return e;
  } catch (e) {
    if (e instanceof ParseError) return null;
    throw e;
  }
}

function collectRefs(e: Expr, out: Set<number>): void {
  switch (e.k) {
    case "n": return;
    case "c": out.add(e.i); return;
    case "neg": collectRefs(e.e, out); return;
    case "bin": collectRefs(e.a, out); collectRefs(e.b, out); return;
    case "if": collectRefs(e.c, out); collectRefs(e.a, out); collectRefs(e.b, out); return;
    case "f":
      for (const it of e.items) {
        if (it.k === "range") for (const c of it.cells) out.add(c);
        else collectRefs(it.e, out);
      }
      return;
  }
}

function floorDiv(a: bigint, b: bigint): bigint {
  let q = a / b;
  if (a % b !== 0n && (a < 0n) !== (b < 0n)) q -= 1n;
  return q;
}

function checked(v: bigint): Val {
  if (v < -LIM || v > LIM) return { err: 3, v: 0n };
  return { err: 0, v };
}

export function spreadsheet(src: bigint[]): bigint[] {
  let text = "";
  for (const c of src) text += String.fromCharCode(Number(c));
  const lines = text.split("\n");
  const defs: (Expr | null)[] = new Array(36).fill(null);
  for (let li = 0; li < lines.length; li++) {
    const line = lines[li];
    if (trimSp(line) === "") continue;
    const err = (e: number): bigint[] => [-1n, BigInt(li + 1), BigInt(e)];
    const eq = line.indexOf("=");
    if (eq < 0) return err(1);
    const name = trimSp(line.slice(0, eq));
    if (!CELL_RE.test(name)) return err(1);
    const idx = cellIndex(name);
    if (defs[idx] !== null) return err(2);
    const e = parseExpr(line.slice(eq + 1));
    if (e === null) return err(3);
    defs[idx] = e;
  }

  // Graph over defined cells.
  const adj: number[][] = [];
  for (let i = 0; i < 36; i++) {
    const s = new Set<number>();
    const d = defs[i];
    if (d !== null) collectRefs(d, s);
    adj.push([...s].filter((j) => defs[j] !== null));
  }
  const inCycle: boolean[] = new Array(36).fill(false);
  for (let x = 0; x < 36; x++) {
    if (defs[x] === null) continue;
    const seen = new Array(36).fill(false);
    const stack = [...adj[x]];
    while (stack.length > 0) {
      const y = stack.pop() as number;
      if (y === x) { inCycle[x] = true; break; }
      if (seen[y]) continue;
      seen[y] = true;
      for (const z of adj[y]) stack.push(z);
    }
  }

  const memo: (Val | null)[] = new Array(36).fill(null);
  const evalCell = (i: number): Val => {
    const d = defs[i];
    if (d === null) return { err: 0, v: 0n };
    if (inCycle[i]) return { err: 1, v: 0n };
    const m = memo[i];
    if (m !== null) return m;
    const r = evalExpr(d);
    memo[i] = r;
    return r;
  };
  const evalExpr = (e: Expr): Val => {
    switch (e.k) {
      case "n": return { err: 0, v: e.v };
      case "c": return evalCell(e.i);
      case "neg": {
        const u = evalExpr(e.e);
        return u.err !== 0 ? u : { err: 0, v: -u.v };
      }
      case "bin": {
        const a = evalExpr(e.a);
        const b = evalExpr(e.b);
        if (a.err !== 0) return a;
        if (b.err !== 0) return b;
        switch (e.op) {
          case "+": return checked(a.v + b.v);
          case "-": return checked(a.v - b.v);
          case "*": return checked(a.v * b.v);
          default:
            if (b.v === 0n) return { err: 2, v: 0n };
            return checked(floorDiv(a.v, b.v));
        }
      }
      case "if": {
        const c = evalExpr(e.c);
        if (c.err !== 0) return c;
        return c.v !== 0n ? evalExpr(e.a) : evalExpr(e.b);
      }
      case "f": {
        const vals: Val[] = [];
        for (const it of e.items) {
          if (it.k === "range") for (const c of it.cells) vals.push(evalCell(c));
          else vals.push(evalExpr(it.e));
        }
        for (const v of vals) if (v.err !== 0) return v;
        if (e.f === "SUM") {
          let s = 0n;
          for (const v of vals) s += v.v;
          return checked(s);
        }
        let best = vals[0].v;
        for (const v of vals) {
          if (e.f === "MIN" ? v.v < best : v.v > best) best = v.v;
        }
        return { err: 0, v: best };
      }
    }
  };

  const out: bigint[] = [];
  for (let i = 0; i < 36; i++) {
    if (defs[i] === null) { out.push(0n, 0n); continue; }
    const v = evalCell(i);
    if (v.err !== 0) out.push(2n, BigInt(v.err));
    else out.push(1n, v.v);
  }
  return out;
}
