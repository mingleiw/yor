type Tok = { k: string; v?: bigint; s?: string; p: number };

const KW = new Set(["if", "else", "while", "print", "break"]);
const TWO = new Set(["==", "!=", "<=", ">=", "&&", "||"]);
const ONE = new Set(["=", "<", ">", "+", "-", "*", "/", "%", "!", "(", ")", "{", "}", ";"]);

function tokenize(src: bigint[]): Tok[] {
  const n = src.length;
  const c = src.map((x) => Number(x));
  const toks: Tok[] = [];
  const isD = (x: number) => x >= 48 && x <= 57;
  const isL = (x: number) => x >= 97 && x <= 122;
  let i = 0;
  for (;;) {
    while (i < n && (c[i] === 32 || c[i] === 10)) i++;
    if (i >= n) { toks.push({ k: "eof", p: n }); break; }
    const ch = c[i];
    if (isD(ch)) {
      let j = i; let v = 0n;
      while (j < n && isD(c[j])) { v = v * 10n + BigInt(c[j] - 48); j++; }
      if (v > 1000000000000n) { toks.push({ k: "bad", p: i }); break; }
      toks.push({ k: "num", v, p: i }); i = j; continue;
    }
    if (isL(ch)) {
      let j = i + 1;
      while (j < n && (isL(c[j]) || isD(c[j]))) j++;
      let s = "";
      for (let q = i; q < j; q++) s += String.fromCharCode(c[q]);
      if (KW.has(s)) toks.push({ k: s, p: i }); else toks.push({ k: "name", s, p: i });
      i = j; continue;
    }
    if (i + 1 < n) {
      const two = String.fromCharCode(ch) + String.fromCharCode(c[i + 1]);
      if (TWO.has(two)) { toks.push({ k: two, p: i }); i += 2; continue; }
    }
    const one = String.fromCharCode(ch);
    if (ONE.has(one)) { toks.push({ k: one, p: i }); i++; continue; }
    toks.push({ k: "bad", p: i });
    break;
  }
  return toks;
}

type Expr =
  | { t: "num"; v: bigint }
  | { t: "var"; s: string }
  | { t: "un"; op: string; e: Expr }
  | { t: "bin"; op: string; a: Expr; b: Expr };

type Stmt =
  | { t: "assign"; s: string; e: Expr }
  | { t: "print"; e: Expr }
  | { t: "if"; c: Expr; th: Stmt[]; el: Stmt[] | null }
  | { t: "while"; c: Expr; body: Stmt[] }
  | { t: "break" };

class SyntaxErr { constructor(public p: number) {} }
class RtErr { constructor(public code: number) {} }
class BreakSig {}

class Parser {
  pos = 0;
  loopDepth = 0;
  constructor(private toks: Tok[]) {}
  peek(): Tok { return this.toks[this.pos]; }
  fail(): never { throw new SyntaxErr(this.peek().p); }
  expect(k: string): Tok {
    const t = this.peek();
    if (t.k !== k) this.fail();
    this.pos++;
    return t;
  }
  program(): Stmt[] {
    const out: Stmt[] = [];
    while (this.peek().k !== "eof") out.push(this.stmt());
    return out;
  }
  block(): Stmt[] {
    this.expect("{");
    const out: Stmt[] = [];
    while (this.peek().k !== "}") out.push(this.stmt());
    this.pos++;
    return out;
  }
  stmt(): Stmt {
    const t = this.peek();
    switch (t.k) {
      case "name": {
        this.pos++;
        this.expect("=");
        const e = this.expr();
        this.expect(";");
        return { t: "assign", s: t.s as string, e };
      }
      case "print": {
        this.pos++;
        const e = this.expr();
        this.expect(";");
        return { t: "print", e };
      }
      case "if": {
        this.pos++;
        const c = this.expr();
        const th = this.block();
        let el: Stmt[] | null = null;
        if (this.peek().k === "else") { this.pos++; el = this.block(); }
        return { t: "if", c, th, el };
      }
      case "while": {
        this.pos++;
        const c = this.expr();
        this.loopDepth++;
        const body = this.block();
        this.loopDepth--;
        return { t: "while", c, body };
      }
      case "break": {
        if (this.loopDepth === 0) this.fail();
        this.pos++;
        this.expect(";");
        return { t: "break" };
      }
      default:
        this.fail();
    }
  }
  level(ops: string[], next: () => Expr): Expr {
    let a = next();
    while (ops.includes(this.peek().k)) {
      const op = this.peek().k;
      this.pos++;
      const b = next();
      a = { t: "bin", op, a, b };
    }
    return a;
  }
  expr(): Expr { return this.level(["||"], () => this.and()); }
  and(): Expr { return this.level(["&&"], () => this.eq()); }
  eq(): Expr { return this.level(["==", "!="], () => this.rel()); }
  rel(): Expr { return this.level(["<", "<=", ">", ">="], () => this.add()); }
  add(): Expr { return this.level(["+", "-"], () => this.mul()); }
  mul(): Expr { return this.level(["*", "/", "%"], () => this.unary()); }
  unary(): Expr {
    const t = this.peek();
    if (t.k === "-" || t.k === "!") { this.pos++; return { t: "un", op: t.k, e: this.unary() }; }
    if (t.k === "num") { this.pos++; return { t: "num", v: t.v as bigint }; }
    if (t.k === "name") { this.pos++; return { t: "var", s: t.s as string }; }
    if (t.k === "(") {
      this.pos++;
      const e = this.expr();
      this.expect(")");
      return e;
    }
    this.fail();
  }
}

const MIN = -(2n ** 63n);
const MAX = 2n ** 63n - 1n;

function chk(v: bigint): bigint {
  if (v < MIN || v > MAX) throw new RtErr(3);
  return v;
}

function floorDiv(a: bigint, b: bigint): bigint {
  let q = a / b;
  if (a % b !== 0n && (a < 0n) !== (b < 0n)) q -= 1n;
  return q;
}

export function mini_lang(src: bigint[]): bigint[] {
  let prog: Stmt[];
  try {
    prog = new Parser(tokenize(src)).program();
  } catch (e) {
    if (e instanceof SyntaxErr) return [-1n, BigInt(e.p)];
    throw e;
  }
  const vars = new Map<string, bigint>();
  const out: bigint[] = [];
  let steps = 0;
  const step = () => {
    if (steps >= 5000) throw new RtErr(4);
    steps++;
  };
  const ev = (e: Expr): bigint => {
    switch (e.t) {
      case "num": return e.v;
      case "var": {
        const v = vars.get(e.s);
        if (v === undefined) throw new RtErr(1);
        return v;
      }
      case "un": {
        const v = ev(e.e);
        if (e.op === "-") return chk(-v);
        return v === 0n ? 1n : 0n;
      }
      case "bin": {
        if (e.op === "&&") {
          if (ev(e.a) === 0n) return 0n;
          return ev(e.b) !== 0n ? 1n : 0n;
        }
        if (e.op === "||") {
          if (ev(e.a) !== 0n) return 1n;
          return ev(e.b) !== 0n ? 1n : 0n;
        }
        const a = ev(e.a);
        const b = ev(e.b);
        switch (e.op) {
          case "+": return chk(a + b);
          case "-": return chk(a - b);
          case "*": return chk(a * b);
          case "/":
            if (b === 0n) throw new RtErr(2);
            return chk(floorDiv(a, b));
          case "%":
            if (b === 0n) throw new RtErr(2);
            return a - b * floorDiv(a, b);
          case "==": return a === b ? 1n : 0n;
          case "!=": return a !== b ? 1n : 0n;
          case "<": return a < b ? 1n : 0n;
          case "<=": return a <= b ? 1n : 0n;
          case ">": return a > b ? 1n : 0n;
          case ">=": return a >= b ? 1n : 0n;
        }
        throw new Error("bad op");
      }
    }
  };
  const run = (ss: Stmt[]): void => {
    for (const s of ss) exec(s);
  };
  const exec = (s: Stmt): void => {
    step();
    switch (s.t) {
      case "assign": {
        const v = ev(s.e);
        vars.set(s.s, v);
        return;
      }
      case "print": {
        const v = ev(s.e);
        if (out.length >= 30) throw new RtErr(5);
        out.push(v);
        return;
      }
      case "if": {
        if (ev(s.c) !== 0n) run(s.th);
        else if (s.el !== null) run(s.el);
        return;
      }
      case "while": {
        for (;;) {
          step();
          if (ev(s.c) === 0n) break;
          try {
            run(s.body);
          } catch (e) {
            if (e instanceof BreakSig) break;
            throw e;
          }
        }
        return;
      }
      case "break":
        throw new BreakSig();
    }
  };
  try {
    run(prog);
  } catch (e) {
    if (e instanceof RtErr) return [BigInt(e.code), ...out];
    throw e;
  }
  return [0n, ...out];
}
