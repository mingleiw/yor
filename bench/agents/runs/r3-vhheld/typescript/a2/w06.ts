type Tok = { k: "num"; v: bigint } | { k: "name"; v: number } | { k: "op"; v: string };

type Node =
  | { t: "num"; v: bigint }
  | { t: "var"; v: number }
  | { t: "un"; op: string; a: Node }
  | { t: "bin"; op: string; a: Node; b: Node };

type Stmt = { assign: number; e: Node };

class CalcError {
  constructor(public code: number) {}
}

const MIN = -(1n << 63n);
const MAX = (1n << 63n) - 1n;

function tokenize(src: string): Tok[] | null {
  const toks: Tok[] = [];
  let i = 0;
  while (i < src.length) {
    const c = src[i];
    if (c === " ") {
      i++;
      continue;
    }
    if (c >= "0" && c <= "9") {
      let j = i;
      while (j < src.length && src[j] >= "0" && src[j] <= "9") j++;
      toks.push({ k: "num", v: BigInt(src.slice(i, j)) });
      i = j;
      continue;
    }
    if (c >= "a" && c <= "z") {
      toks.push({ k: "name", v: c.charCodeAt(0) - 97 });
      i++;
      continue;
    }
    const two = src.slice(i, i + 2);
    if (two === "**" || two === "<<" || two === ">>") {
      toks.push({ k: "op", v: two });
      i += 2;
      continue;
    }
    if ("+-*/%&|^~=;()".includes(c)) {
      toks.push({ k: "op", v: c });
      i++;
      continue;
    }
    return null;
  }
  return toks;
}

class Parser {
  pos = 0;
  constructor(private toks: Tok[]) {}
  peekOp(): string | null {
    const t = this.toks[this.pos];
    return t && t.k === "op" ? t.v : null;
  }
  fail(): never {
    throw new CalcError(1);
  }
  expectOp(op: string): void {
    if (this.peekOp() !== op) this.fail();
    this.pos++;
  }
  program(): Stmt[] {
    const stmts: Stmt[] = [this.stmt()];
    while (this.pos < this.toks.length) {
      this.expectOp(";");
      stmts.push(this.stmt());
    }
    return stmts;
  }
  stmt(): Stmt {
    const t0 = this.toks[this.pos];
    const t1 = this.toks[this.pos + 1];
    if (t0 && t0.k === "name" && t1 && t1.k === "op" && t1.v === "=") {
      this.pos += 2;
      return { assign: t0.v, e: this.expr() };
    }
    return { assign: -1, e: this.expr() };
  }
  binLevel(ops: string[], next: () => Node): Node {
    let a = next();
    for (;;) {
      const op = this.peekOp();
      if (op !== null && ops.includes(op)) {
        this.pos++;
        const b = next();
        a = { t: "bin", op, a, b };
      } else return a;
    }
  }
  expr(): Node {
    return this.binLevel(["|"], () => this.xor());
  }
  xor(): Node {
    return this.binLevel(["^"], () => this.and());
  }
  and(): Node {
    return this.binLevel(["&"], () => this.shift());
  }
  shift(): Node {
    return this.binLevel(["<<", ">>"], () => this.sum());
  }
  sum(): Node {
    return this.binLevel(["+", "-"], () => this.product());
  }
  product(): Node {
    return this.binLevel(["*", "/", "%"], () => this.unary());
  }
  unary(): Node {
    const op = this.peekOp();
    if (op === "-" || op === "~") {
      this.pos++;
      return { t: "un", op, a: this.unary() };
    }
    return this.power();
  }
  power(): Node {
    const a = this.primary();
    if (this.peekOp() === "**") {
      this.pos++;
      const b = this.unary();
      return { t: "bin", op: "**", a, b };
    }
    return a;
  }
  primary(): Node {
    const t = this.toks[this.pos];
    if (!t) this.fail();
    if (t.k === "num") {
      this.pos++;
      return { t: "num", v: t.v };
    }
    if (t.k === "name") {
      this.pos++;
      return { t: "var", v: t.v };
    }
    if (t.v === "(") {
      this.pos++;
      const e = this.expr();
      this.expectOp(")");
      return e;
    }
    this.fail();
  }
}

function chk(v: bigint): bigint {
  if (v < MIN || v > MAX) throw new CalcError(3);
  return v;
}

function evalNode(n: Node, vars: (bigint | undefined)[]): bigint {
  switch (n.t) {
    case "num":
      return chk(n.v);
    case "var": {
      const v = vars[n.v];
      if (v === undefined) throw new CalcError(6);
      return v;
    }
    case "un": {
      const a = evalNode(n.a, vars);
      if (n.op === "-") return chk(-a);
      return -a - 1n;
    }
    case "bin": {
      const a = evalNode(n.a, vars);
      const b = evalNode(n.b, vars);
      switch (n.op) {
        case "+":
          return chk(a + b);
        case "-":
          return chk(a - b);
        case "*":
          return chk(a * b);
        case "/":
        case "%": {
          if (b === 0n) throw new CalcError(2);
          const m = b < 0n ? -b : b;
          let r = a % m;
          if (r < 0n) r += m;
          if (n.op === "%") return r;
          return chk((a - r) / b);
        }
        case "&":
          return a & b;
        case "|":
          return a | b;
        case "^":
          return a ^ b;
        case "<<":
          if (b < 0n || b > 63n) throw new CalcError(5);
          return chk(a * (1n << b));
        case ">>":
          if (b < 0n || b > 63n) throw new CalcError(5);
          return a >> b;
        case "**": {
          if (b < 0n) throw new CalcError(4);
          if (b === 0n) return 1n;
          if (a === 0n || a === 1n) return a;
          if (a === -1n) return b % 2n === 0n ? 1n : -1n;
          if (b > 64n) throw new CalcError(3);
          return chk(a ** b);
        }
      }
      throw new Error("unreachable");
    }
  }
}

export function calc_program(s: bigint[]): bigint[] {
  const src = s.map((c) => String.fromCharCode(Number(c))).join("");
  const toks = tokenize(src);
  if (toks === null) return [1n, 0n];
  let stmts: Stmt[];
  try {
    stmts = new Parser(toks).program();
  } catch (e) {
    if (e instanceof CalcError) return [BigInt(e.code), 0n];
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
    if (e instanceof CalcError) return [BigInt(e.code), 0n];
    throw e;
  }
  return [0n, last];
}
