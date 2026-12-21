type Tok = { t: 0; v: bigint } | { t: 1; c: string };
type Node = { k: 0; v: bigint } | { k: 1; e: Node } | { k: 2; op: string; l: Node; r: Node };

const MIN64 = -(1n << 63n);
const MAX64 = (1n << 63n) - 1n;

class SyntaxErr extends Error {}
class EvalErr extends Error {
  code: bigint;
  constructor(code: bigint) {
    super("eval");
    this.code = code;
  }
}

function floorDiv(a: bigint, b: bigint): bigint {
  let q = a / b;
  if (a % b !== 0n && (a < 0n) !== (b < 0n)) q -= 1n;
  return q;
}

function check(x: bigint): bigint {
  if (x < MIN64 || x > MAX64) throw new EvalErr(3n);
  return x;
}

export function eval_expr(s: bigint[]): bigint[] {
  const toks: Tok[] = [];
  let i = 0;
  const n = s.length;
  while (i < n) {
    const c = Number(s[i]);
    if (c === 32) {
      i++;
      continue;
    }
    if (c >= 48 && c <= 57) {
      let v = 0n;
      while (i < n && Number(s[i]) >= 48 && Number(s[i]) <= 57) {
        v = v * 10n + BigInt(Number(s[i]) - 48);
        i++;
      }
      toks.push({ t: 0, v });
      continue;
    }
    const ch = String.fromCharCode(c);
    if ("+-*/%()".indexOf(ch) >= 0 && c < 128 && c >= 0) {
      toks.push({ t: 1, c: ch });
      i++;
      continue;
    }
    return [1n, 0n];
  }

  let pos = 0;
  const isOp = (chs: string): string | null => {
    if (pos < toks.length) {
      const t = toks[pos];
      if (t.t === 1 && chs.indexOf(t.c) >= 0) return t.c;
    }
    return null;
  };
  const parseExpr = (): Node => {
    let l = parseTerm();
    for (;;) {
      const op = isOp("+-");
      if (op === null) break;
      pos++;
      const r = parseTerm();
      l = { k: 2, op, l, r };
    }
    return l;
  };
  const parseTerm = (): Node => {
    let l = parseUnary();
    for (;;) {
      const op = isOp("*/%");
      if (op === null) break;
      pos++;
      const r = parseUnary();
      l = { k: 2, op, l, r };
    }
    return l;
  };
  const parseUnary = (): Node => {
    if (isOp("-") !== null) {
      pos++;
      return { k: 1, e: parseUnary() };
    }
    return parsePrimary();
  };
  const parsePrimary = (): Node => {
    if (pos >= toks.length) throw new SyntaxErr();
    const t = toks[pos];
    if (t.t === 0) {
      pos++;
      return { k: 0, v: t.v };
    }
    if (t.c === "(") {
      pos++;
      const e = parseExpr();
      if (isOp(")") === null) throw new SyntaxErr();
      pos++;
      return e;
    }
    throw new SyntaxErr();
  };

  let root: Node;
  try {
    root = parseExpr();
    if (pos !== toks.length) throw new SyntaxErr();
  } catch (e) {
    if (e instanceof SyntaxErr) return [1n, 0n];
    throw e;
  }

  const ev = (nd: Node): bigint => {
    if (nd.k === 0) return check(nd.v);
    if (nd.k === 1) return check(-ev(nd.e));
    const a = ev(nd.l);
    const b = ev(nd.r);
    switch (nd.op) {
      case "+":
        return check(a + b);
      case "-":
        return check(a - b);
      case "*":
        return check(a * b);
      case "/":
        if (b === 0n) throw new EvalErr(2n);
        return check(floorDiv(a, b));
      default:
        if (b === 0n) throw new EvalErr(2n);
        return check(a - b * floorDiv(a, b));
    }
  };
  try {
    return [0n, ev(root)];
  } catch (e) {
    if (e instanceof EvalErr) return [e.code, 0n];
    throw e;
  }
}
