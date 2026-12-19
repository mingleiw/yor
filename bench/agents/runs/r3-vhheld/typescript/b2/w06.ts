type Tok = { k: "num"; v: bigint } | { k: "name"; v: number } | { k: "op"; v: string };
type Node =
  | { t: "num"; v: bigint }
  | { t: "var"; v: number }
  | { t: "un"; op: string; a: Node }
  | { t: "bin"; op: string; a: Node; b: Node };
type Stmt = { assign: number; e: Node }; // assign = -1 for expression

class CalcErr { constructor(public code: number) {} }

const MIN = -(1n << 63n);
const MAX = (1n << 63n) - 1n;

function tokenize(s: bigint[]): Tok[] | null {
  const toks: Tok[] = [];
  const n = s.length;
  const c = s.map((x) => Number(x));
  let i = 0;
  while (i < n) {
    const ch = c[i];
    if (ch === 32) { i++; continue; }
    if (ch >= 48 && ch <= 57) {
      let j = i;
      let v = 0n;
      while (j < n && c[j] >= 48 && c[j] <= 57) { v = v * 10n + BigInt(c[j] - 48); j++; }
      toks.push({ k: "num", v });
      i = j;
      continue;
    }
    if (ch >= 97 && ch <= 122) { toks.push({ k: "name", v: ch - 97 }); i++; continue; }
    const two = i + 1 < n ? String.fromCharCode(ch, c[i + 1]) : "";
    if (two === "**" || two === "<<" || two === ">>") { toks.push({ k: "op", v: two }); i += 2; continue; }
    const one = String.fromCharCode(ch);
    if ("+-*/%&|^~=;()".includes(one)) { toks.push({ k: "op", v: one }); i++; continue; }
    return null;
  }
  return toks;
}

class Parser {
  p = 0;
  constructor(public toks: Tok[]) {}
  peekOp(): string | null {
    const t = this.toks[this.p];
    return t && t.k === "op" ? t.v : null;
  }
  fail(): never { throw new CalcErr(1); }
  program(): Stmt[] {
    const stmts: Stmt[] = [this.stmt()];
    while (this.peekOp() === ";") { this.p++; stmts.push(this.stmt()); }
    if (this.p !== this.toks.length) this.fail();
    return stmts;
  }
  stmt(): Stmt {
    const t = this.toks[this.p];
    const t2 = this.toks[this.p + 1];
    if (t && t.k === "name" && t2 && t2.k === "op" && t2.v === "=") {
      this.p += 2;
      return { assign: t.v, e: this.expr() };
    }
    return { assign: -1, e: this.expr() };
  }
  binLevel(ops: string[], next: () => Node): Node {
    let a = next();
    for (;;) {
      const o = this.peekOp();
      if (o !== null && ops.includes(o)) {
        this.p++;
        const b = next();
        a = { t: "bin", op: o, a, b };
      } else return a;
    }
  }
  expr(): Node { return this.binLevel(["|"], () => this.xor()); }
  xor(): Node { return this.binLevel(["^"], () => this.and()); }
  and(): Node { return this.binLevel(["&"], () => this.shift()); }
  shift(): Node { return this.binLevel(["<<", ">>"], () => this.sum()); }
  sum(): Node { return this.binLevel(["+", "-"], () => this.product()); }
  product(): Node { return this.binLevel(["*", "/", "%"], () => this.unary()); }
  unary(): Node {
    const o = this.peekOp();
    if (o === "-" || o === "~") { this.p++; return { t: "un", op: o, a: this.unary() }; }
    return this.power();
  }
  power(): Node {
    const a = this.primary();
    if (this.peekOp() === "**") { this.p++; const b = this.unary(); return { t: "bin", op: "**", a, b }; }
    return a;
  }
  primary(): Node {
    const t = this.toks[this.p];
    if (!t) this.fail();
    if (t.k === "num") { this.p++; return { t: "num", v: t.v }; }
    if (t.k === "name") { this.p++; return { t: "var", v: t.v }; }
    if (t.v === "(") {
      this.p++;
      const e = this.expr();
      if (this.peekOp() !== ")") this.fail();
      this.p++;
      return e;
    }
    this.fail();
  }
}

function chk(x: bigint): bigint {
  if (x < MIN || x > MAX) throw new CalcErr(3);
  return x;
}

function pow(a: bigint, b: bigint): bigint {
  if (b < 0n) throw new CalcErr(4);
  if (b === 0n) return 1n;
  if (a === 0n) return 0n;
  if (a === 1n) return 1n;
  if (a === -1n) return b % 2n === 0n ? 1n : -1n;
  if (b > 64n) throw new CalcErr(3);
  let r = 1n;
  for (let i = 0n; i < b; i++) r *= a;
  return chk(r);
}

function evalNode(n: Node, vars: (bigint | undefined)[]): bigint {
  switch (n.t) {
    case "num": return chk(n.v);
    case "var": {
      const v = vars[n.v];
      if (v === undefined) throw new CalcErr(6);
      return v;
    }
    case "un": {
      const a = evalNode(n.a, vars);
      return n.op === "-" ? chk(-a) : -a - 1n;
    }
    case "bin": {
      const a = evalNode(n.a, vars);
      const b = evalNode(n.b, vars);
      switch (n.op) {
        case "+": return chk(a + b);
        case "-": return chk(a - b);
        case "*": return chk(a * b);
        case "/":
        case "%": {
          if (b === 0n) throw new CalcErr(2);
          const ab = b < 0n ? -b : b;
          let r = a % b;
          if (r < 0n) r += ab;
          if (n.op === "%") return r;
          const q = (a - r) / b;
          return chk(q);
        }
        case "&": return a & b;
        case "|": return a | b;
        case "^": return a ^ b;
        case "<<":
          if (b < 0n || b > 63n) throw new CalcErr(5);
          return chk(a * (1n << b));
        case ">>":
          if (b < 0n || b > 63n) throw new CalcErr(5);
          return a >> b;
        case "**": return pow(a, b);
      }
    }
  }
  throw new Error("unreachable");
}

export function calc_program(s: bigint[]): bigint[] {
  const toks = tokenize(s);
  if (toks === null) return [1n, 0n];
  let stmts: Stmt[];
  try {
    stmts = new Parser(toks).program();
  } catch (e) {
    if (e instanceof CalcErr) return [BigInt(e.code), 0n];
    throw e;
  }
  const vars: (bigint | undefined)[] = new Array(26).fill(undefined);
  let last = 0n;
  try {
    for (const st of stmts) {
      const v = evalNode(st.e, vars);
      if (st.assign >= 0) vars[st.assign] = v;
      last = v;
    }
  } catch (e) {
    if (e instanceof CalcErr) return [BigInt(e.code), 0n];
    throw e;
  }
  return [0n, last];
}
