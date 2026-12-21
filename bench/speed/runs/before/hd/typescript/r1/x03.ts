const MAXV = 9223372036854775807n;
const MINV = -9223372036854775808n;

type Tok = { k: 'n'; v: bigint } | { k: 'o'; c: string };
type Node =
  | { t: 'num'; v: bigint }
  | { t: 'neg'; e: Node }
  | { t: 'bin'; op: string; l: Node; r: Node };

class EvalErr {
  constructor(public code: bigint) {}
}

function tokenize(s: bigint[]): Tok[] | null {
  const toks: Tok[] = [];
  let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (c === 32n) { i++; continue; }
    if (c >= 48n && c <= 57n) {
      let v = 0n;
      while (i < s.length && s[i] >= 48n && s[i] <= 57n) {
        v = v * 10n + (s[i] - 48n);
        i++;
      }
      toks.push({ k: 'n', v });
      continue;
    }
    if (c === 43n || c === 45n || c === 42n || c === 47n || c === 37n || c === 40n || c === 41n) {
      toks.push({ k: 'o', c: String.fromCharCode(Number(c)) });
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
    return t !== undefined && t.k === 'o' ? t.c : null;
  }
  expr(): Node | null {
    let l = this.term();
    if (l === null) return null;
    for (;;) {
      const op = this.peekOp();
      if (op !== '+' && op !== '-') break;
      this.pos++;
      const r = this.term();
      if (r === null) return null;
      l = { t: 'bin', op, l, r };
    }
    return l;
  }
  term(): Node | null {
    let l = this.unary();
    if (l === null) return null;
    for (;;) {
      const op = this.peekOp();
      if (op !== '*' && op !== '/' && op !== '%') break;
      this.pos++;
      const r = this.unary();
      if (r === null) return null;
      l = { t: 'bin', op, l, r };
    }
    return l;
  }
  unary(): Node | null {
    if (this.peekOp() === '-') {
      this.pos++;
      const e = this.unary();
      if (e === null) return null;
      return { t: 'neg', e };
    }
    return this.primary();
  }
  primary(): Node | null {
    const t = this.toks[this.pos];
    if (t === undefined) return null;
    if (t.k === 'n') { this.pos++; return { t: 'num', v: t.v }; }
    if (t.c === '(') {
      this.pos++;
      const e = this.expr();
      if (e === null) return null;
      if (this.peekOp() !== ')') return null;
      this.pos++;
      return e;
    }
    return null;
  }
}

function chk(v: bigint): bigint {
  if (v > MAXV || v < MINV) throw new EvalErr(3n);
  return v;
}

function floorDiv(a: bigint, b: bigint): bigint {
  let q = a / b;
  if (a % b !== 0n && ((a < 0n) !== (b < 0n))) q -= 1n;
  return q;
}

function ev(n: Node): bigint {
  if (n.t === 'num') return chk(n.v);
  if (n.t === 'neg') return chk(-ev(n.e));
  const a = ev(n.l);
  const b = ev(n.r);
  switch (n.op) {
    case '+': return chk(a + b);
    case '-': return chk(a - b);
    case '*': return chk(a * b);
    case '/':
      if (b === 0n) throw new EvalErr(2n);
      return chk(floorDiv(a, b));
    default:
      if (b === 0n) throw new EvalErr(2n);
      return chk(a - b * floorDiv(a, b));
  }
}

export function eval_expr(s: bigint[]): bigint[] {
  const toks = tokenize(s);
  if (toks === null || toks.length === 0) return [1n, 0n];
  const p = new Parser(toks);
  const ast = p.expr();
  if (ast === null || p.pos !== toks.length) return [1n, 0n];
  try {
    return [0n, ev(ast)];
  } catch (e) {
    if (e instanceof EvalErr) return [e.code, 0n];
    throw e;
  }
}
