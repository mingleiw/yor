type Node =
  | { k: "num"; v: bigint }
  | { k: "neg"; a: Node }
  | { k: "bin"; op: string; a: Node; b: Node };

const MIN = -(1n << 63n);
const MAX = (1n << 63n) - 1n;

class EvalError {
  constructor(public code: bigint) {}
}

function floorDiv(a: bigint, b: bigint): bigint {
  const q = a / b;
  if ((a % b !== 0n) && ((a < 0n) !== (b < 0n))) return q - 1n;
  return q;
}

export function eval_expr(s: bigint[]): bigint[] {
  // tokenize
  const toks: string[] = [];
  const nums: bigint[] = [];
  let i = 0;
  const n = s.length;
  while (i < n) {
    const c = s[i];
    if (c === 32n) { i++; continue; }
    if (c >= 48n && c <= 57n) {
      let v = 0n;
      while (i < n && s[i] >= 48n && s[i] <= 57n) { v = v * 10n + (s[i] - 48n); i++; }
      toks.push("n");
      nums.push(v);
      continue;
    }
    if (c === 43n) toks.push("+");
    else if (c === 45n) toks.push("-");
    else if (c === 42n) toks.push("*");
    else if (c === 47n) toks.push("/");
    else if (c === 37n) toks.push("%");
    else if (c === 40n) toks.push("(");
    else if (c === 41n) toks.push(")");
    else return [1n, 0n];
    nums.push(0n);
    i++;
  }
  let p = 0;
  let bad = false;
  const peek = (): string => (p < toks.length ? toks[p] : "");
  function parseExpr(): Node {
    let a = parseTerm();
    while (!bad && (peek() === "+" || peek() === "-")) {
      const op = toks[p++];
      const b = parseTerm();
      a = { k: "bin", op, a, b };
    }
    return a;
  }
  function parseTerm(): Node {
    let a = parseUnary();
    while (!bad && (peek() === "*" || peek() === "/" || peek() === "%")) {
      const op = toks[p++];
      const b = parseUnary();
      a = { k: "bin", op, a, b };
    }
    return a;
  }
  function parseUnary(): Node {
    if (bad) return { k: "num", v: 0n };
    if (peek() === "-") { p++; return { k: "neg", a: parseUnary() }; }
    return parsePrimary();
  }
  function parsePrimary(): Node {
    if (bad) return { k: "num", v: 0n };
    const t = peek();
    if (t === "n") { const v = nums[p]; p++; return { k: "num", v }; }
    if (t === "(") {
      p++;
      const e = parseExpr();
      if (bad) return e;
      if (peek() !== ")") { bad = true; return e; }
      p++;
      return e;
    }
    bad = true;
    return { k: "num", v: 0n };
  }
  const root = parseExpr();
  if (bad || p !== toks.length) return [1n, 0n];

  const chk = (v: bigint): bigint => {
    if (v < MIN || v > MAX) throw new EvalError(3n);
    return v;
  };
  function ev(nd: Node): bigint {
    if (nd.k === "num") return chk(nd.v);
    if (nd.k === "neg") return chk(-ev(nd.a));
    const a = ev(nd.a);
    const b = ev(nd.b);
    switch (nd.op) {
      case "+": return chk(a + b);
      case "-": return chk(a - b);
      case "*": return chk(a * b);
      case "/":
        if (b === 0n) throw new EvalError(2n);
        return chk(floorDiv(a, b));
      default:
        if (b === 0n) throw new EvalError(2n);
        return chk(a - b * floorDiv(a, b));
    }
  }
  try {
    return [0n, ev(root)];
  } catch (e) {
    if (e instanceof EvalError) return [e.code, 0n];
    throw e;
  }
}
