type Tok = { k: string; v: bigint; pos: number; text: string };

type Expr =
  | { t: "num"; v: bigint }
  | { t: "var"; n: string }
  | { t: "un"; op: string; e: Expr }
  | { t: "bin"; op: string; l: Expr; r: Expr };

type Stmt =
  | { t: "asg"; n: string; e: Expr }
  | { t: "print"; e: Expr }
  | { t: "if"; c: Expr; b: Stmt[]; eb: Stmt[] | null }
  | { t: "while"; c: Expr; b: Stmt[] }
  | { t: "break" };

class SynErr {
  constructor(public pos: number) {}
}
class RtErr {
  constructor(public code: number) {}
}
class BreakSig {}

const KEYWORDS = new Set(["if", "else", "while", "print", "break"]);
const TWO = new Set(["==", "!=", "<=", ">=", "&&", "||"]);
const ONE = "=<>+-*/%!(){};";
const LIMIT = 10n ** 12n;
const MIN = -(2n ** 63n);
const MAX = 2n ** 63n - 1n;

function isDigit(c: string): boolean {
  return c >= "0" && c <= "9";
}
function isLower(c: string): boolean {
  return c >= "a" && c <= "z";
}

function tokenize(s: string): Tok[] {
  const toks: Tok[] = [];
  const n = s.length;
  let i = 0;
  while (i < n) {
    const c = s[i];
    if (c === " " || c === "\n") {
      i++;
      continue;
    }
    if (isDigit(c)) {
      let j = i;
      while (j < n && isDigit(s[j])) j++;
      const v = BigInt(s.slice(i, j));
      if (v > LIMIT) {
        toks.push({ k: "BAD", v: 0n, pos: i, text: "" });
        return toks;
      }
      toks.push({ k: "num", v, pos: i, text: "" });
      i = j;
      continue;
    }
    if (isLower(c)) {
      let j = i + 1;
      while (j < n && (isLower(s[j]) || isDigit(s[j]))) j++;
      const w = s.slice(i, j);
      if (KEYWORDS.has(w)) toks.push({ k: w, v: 0n, pos: i, text: w });
      else toks.push({ k: "name", v: 0n, pos: i, text: w });
      i = j;
      continue;
    }
    const two = s.substr(i, 2);
    if (two.length === 2 && TWO.has(two)) {
      toks.push({ k: two, v: 0n, pos: i, text: two });
      i += 2;
      continue;
    }
    if (ONE.indexOf(c) >= 0) {
      toks.push({ k: c, v: 0n, pos: i, text: c });
      i++;
      continue;
    }
    toks.push({ k: "BAD", v: 0n, pos: i, text: "" });
    return toks;
  }
  toks.push({ k: "EOF", v: 0n, pos: n, text: "" });
  return toks;
}

class Parser {
  i = 0;
  loopDepth = 0;
  constructor(private t: Tok[]) {}
  peek(): Tok {
    return this.t[this.i];
  }
  fail(): never {
    throw new SynErr(this.peek().pos);
  }
  expect(k: string): Tok {
    if (this.peek().k !== k) this.fail();
    return this.t[this.i++];
  }
  program(): Stmt[] {
    const ss: Stmt[] = [];
    while (this.peek().k !== "EOF") ss.push(this.stmt());
    return ss;
  }
  block(): Stmt[] {
    this.expect("{");
    const ss: Stmt[] = [];
    while (this.peek().k !== "}") ss.push(this.stmt());
    this.i++;
    return ss;
  }
  stmt(): Stmt {
    const tk = this.peek();
    switch (tk.k) {
      case "name": {
        this.i++;
        this.expect("=");
        const e = this.expr();
        this.expect(";");
        return { t: "asg", n: tk.text, e };
      }
      case "print": {
        this.i++;
        const e = this.expr();
        this.expect(";");
        return { t: "print", e };
      }
      case "if": {
        this.i++;
        const c = this.expr();
        const b = this.block();
        let eb: Stmt[] | null = null;
        if (this.peek().k === "else") {
          this.i++;
          eb = this.block();
        }
        return { t: "if", c, b, eb };
      }
      case "while": {
        this.i++;
        const c = this.expr();
        this.loopDepth++;
        const b = this.block();
        this.loopDepth--;
        return { t: "while", c, b };
      }
      case "break": {
        if (this.loopDepth === 0) this.fail();
        this.i++;
        this.expect(";");
        return { t: "break" };
      }
      default:
        return this.fail();
    }
  }
  binLevel(ops: string[], next: () => Expr): Expr {
    let l = next();
    while (ops.indexOf(this.peek().k) >= 0) {
      const op = this.t[this.i++].k;
      const r = next();
      l = { t: "bin", op, l, r };
    }
    return l;
  }
  expr(): Expr {
    return this.binLevel(["||"], () => this.and());
  }
  and(): Expr {
    return this.binLevel(["&&"], () => this.eq());
  }
  eq(): Expr {
    return this.binLevel(["==", "!="], () => this.rel());
  }
  rel(): Expr {
    return this.binLevel(["<", "<=", ">", ">="], () => this.add());
  }
  add(): Expr {
    return this.binLevel(["+", "-"], () => this.mul());
  }
  mul(): Expr {
    return this.binLevel(["*", "/", "%"], () => this.unary());
  }
  unary(): Expr {
    const tk = this.peek();
    if (tk.k === "-" || tk.k === "!") {
      this.i++;
      return { t: "un", op: tk.k, e: this.unary() };
    }
    if (tk.k === "num") {
      this.i++;
      return { t: "num", v: tk.v };
    }
    if (tk.k === "name") {
      this.i++;
      return { t: "var", n: tk.text };
    }
    if (tk.k === "(") {
      this.i++;
      const e = this.expr();
      this.expect(")");
      return e;
    }
    return this.fail();
  }
}

function fdiv(a: bigint, b: bigint): bigint {
  let q = a / b;
  if (a % b !== 0n && (a < 0n) !== (b < 0n)) q -= 1n;
  return q;
}

function chk(v: bigint): bigint {
  if (v < MIN || v > MAX) throw new RtErr(3);
  return v;
}

export function mini_lang(src: bigint[]): bigint[] {
  let s = "";
  for (const c of src) s += String.fromCharCode(Number(c));
  let prog: Stmt[];
  try {
    prog = new Parser(tokenize(s)).program();
  } catch (e) {
    if (e instanceof SynErr) return [-1n, BigInt(e.pos)];
    throw e;
  }

  const vars = new Map<string, bigint>();
  const out: bigint[] = [];
  let steps = 0;
  const tick = (): void => {
    if (steps >= 5000) throw new RtErr(4);
    steps++;
  };

  const ev = (e: Expr): bigint => {
    switch (e.t) {
      case "num":
        return e.v;
      case "var": {
        const v = vars.get(e.n);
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
          if (ev(e.l) === 0n) return 0n;
          return ev(e.r) !== 0n ? 1n : 0n;
        }
        if (e.op === "||") {
          if (ev(e.l) !== 0n) return 1n;
          return ev(e.r) !== 0n ? 1n : 0n;
        }
        const a = ev(e.l);
        const b = ev(e.r);
        switch (e.op) {
          case "+":
            return chk(a + b);
          case "-":
            return chk(a - b);
          case "*":
            return chk(a * b);
          case "/":
            if (b === 0n) throw new RtErr(2);
            return chk(fdiv(a, b));
          case "%":
            if (b === 0n) throw new RtErr(2);
            return a - b * fdiv(a, b);
          case "==":
            return a === b ? 1n : 0n;
          case "!=":
            return a !== b ? 1n : 0n;
          case "<":
            return a < b ? 1n : 0n;
          case "<=":
            return a <= b ? 1n : 0n;
          case ">":
            return a > b ? 1n : 0n;
          case ">=":
            return a >= b ? 1n : 0n;
        }
        throw new Error("bad op " + e.op);
      }
    }
  };

  const execList = (ss: Stmt[]): void => {
    for (const st of ss) exec(st);
  };
  const exec = (st: Stmt): void => {
    tick();
    switch (st.t) {
      case "asg":
        vars.set(st.n, ev(st.e));
        return;
      case "print": {
        const v = ev(st.e);
        if (out.length >= 30) throw new RtErr(5);
        out.push(v);
        return;
      }
      case "if":
        if (ev(st.c) !== 0n) execList(st.b);
        else if (st.eb !== null) execList(st.eb);
        return;
      case "while":
        for (;;) {
          tick();
          if (ev(st.c) === 0n) break;
          try {
            execList(st.b);
          } catch (e) {
            if (e instanceof BreakSig) break;
            throw e;
          }
        }
        return;
      case "break":
        throw new BreakSig();
    }
  };

  try {
    execList(prog);
  } catch (e) {
    if (e instanceof RtErr) return [BigInt(e.code), ...out];
    throw e;
  }
  return [0n, ...out];
}
