type Node =
  | { k: "num"; v: bigint }
  | { k: "neg"; e: Node }
  | { k: "bin"; op: string; l: Node; r: Node };

const MIN = -(1n << 63n);
const MAX = (1n << 63n) - 1n;

class SyntaxErr extends Error {}
class EvalErr extends Error {
  constructor(public code: bigint) { super(); }
}

type Tok = { t: "num"; v: bigint } | { t: "op"; c: string };

function tokenize(s: bigint[]): Tok[] {
  const toks: Tok[] = [];
  let i = 0;
  const n = s.length;
  while (i < n) {
    const c = s[i];
    if (c === 32n) { i++; continue; }
    if (c >= 48n && c <= 57n) {
      let v = 0n;
      while (i < n && s[i] >= 48n && s[i] <= 57n) { v = v * 10n + (s[i] - 48n); i++; }
      toks.push({ t: "num", v });
      continue;
    }
    if (c === 43n || c === 45n || c === 42n || c === 47n || c === 37n || c === 40n || c === 41n) {
      toks.push({ t: "op", c: String.fromCharCode(Number(c)) });
      i++;
      continue;
    }
    throw new SyntaxErr();
  }
  return toks;
}

function parse(toks: Tok[]): Node {
  let p = 0;
  const peekOp = (): string | null => {
    const t = toks[p];
    return t !== undefined && t.t === "op" ? t.c : null;
  };
  const expr = (): Node => {
    let l = term();
    for (;;) {
      const o = peekOp();
      if (o === "+" || o === "-") { p++; const r = term(); l = { k: "bin", op: o, l, r }; }
      else return l;
    }
  };
  const term = (): Node => {
    let l = unary();
    for (;;) {
      const o = peekOp();
      if (o === "*" || o === "/" || o === "%") { p++; const r = unary(); l = { k: "bin", op: o, l, r }; }
      else return l;
    }
  };
  const unary = (): Node => {
    if (peekOp() === "-") { p++; return { k: "neg", e: unary() }; }
    return primary();
  };
  const primary = (): Node => {
    const t = toks[p];
    if (t === undefined) throw new SyntaxErr();
    if (t.t === "num") { p++; return { k: "num", v: t.v }; }
    if (t.c === "(") {
      p++;
      const e = expr();
      if (peekOp() !== ")") throw new SyntaxErr();
      p++;
      return e;
    }
    throw new SyntaxErr();
  };
  const e = expr();
  if (p !== toks.length) throw new SyntaxErr();
  return e;
}

function chk(v: bigint): bigint {
  if (v < MIN || v > MAX) throw new EvalErr(3n);
  return v;
}

function floorDiv(a: bigint, b: bigint): bigint {
  let q = a / b; // truncates toward zero
  if ((a % b !== 0n) && ((a < 0n) !== (b < 0n))) q -= 1n;
  return q;
}

function evaluate(n: Node): bigint {
  switch (n.k) {
    case "num": return chk(n.v);
    case "neg": return chk(-evaluate(n.e));
    case "bin": {
      const a = evaluate(n.l);
      const b = evaluate(n.r);
      switch (n.op) {
        case "+": return chk(a + b);
        case "-": return chk(a - b);
        case "*": return chk(a * b);
        case "/":
          if (b === 0n) throw new EvalErr(2n);
          return chk(floorDiv(a, b));
        default:
          if (b === 0n) throw new EvalErr(2n);
          return chk(a - b * floorDiv(a, b));
      }
    }
  }
}

export function eval_expr(s: bigint[]): bigint[] {
  let ast: Node;
  try {
    ast = parse(tokenize(s));
  } catch (e) {
    if (e instanceof SyntaxErr) return [1n, 0n];
    throw e;
  }
  try {
    return [0n, evaluate(ast)];
  } catch (e) {
    if (e instanceof EvalErr) return [e.code, 0n];
    throw e;
  }
}
