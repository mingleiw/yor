const MAXI = (1n << 63n) - 1n;
const MINI = -(1n << 63n);

type Node =
  | { k: "num"; v: bigint }
  | { k: "un"; op: string; a: Node }
  | { k: "bin"; op: string; a: Node; b: Node }
  | { k: "cond"; c: Node; a: Node; b: Node };

class SyntaxErr extends Error {}
class EvalErr extends Error {
  constructor(public code: bigint) {
    super("eval");
  }
}

interface Tok {
  t: string; // "num" or operator text
  v?: bigint;
}

function tokenize(s: bigint[]): Tok[] | null {
  const toks: Tok[] = [];
  const n = s.length;
  let i = 0;
  const ch = (k: number): number => (k < n ? Number(s[k]) : -1);
  const two = ["||", "&&", "==", "!=", "<=", ">="];
  const one = "<>+-*/%!?:()";
  while (i < n) {
    const c = ch(i);
    if (c === 32) {
      i++;
      continue;
    }
    if (c >= 48 && c <= 57) {
      let v = 0n;
      while (i < n && ch(i) >= 48 && ch(i) <= 57) {
        v = v * 10n + BigInt(ch(i) - 48);
        i++;
      }
      toks.push({ t: "num", v });
      continue;
    }
    if (c < 0 || c > 127) return null;
    const c2 = ch(i + 1);
    if (c2 >= 0 && c2 <= 127) {
      const pair = String.fromCharCode(c) + String.fromCharCode(c2);
      if (two.includes(pair)) {
        toks.push({ t: pair });
        i += 2;
        continue;
      }
    }
    const single = String.fromCharCode(c);
    if (one.includes(single)) {
      toks.push({ t: single });
      i++;
      continue;
    }
    return null;
  }
  return toks;
}

function parse(toks: Tok[]): Node {
  let p = 0;
  const peek = (): string | null => (p < toks.length ? toks[p].t : null);
  const expect = (t: string): void => {
    if (peek() !== t) throw new SyntaxErr();
    p++;
  };
  function cond(): Node {
    const c = or();
    if (peek() === "?") {
      p++;
      const a = cond();
      expect(":");
      const b = cond();
      return { k: "cond", c, a, b };
    }
    return c;
  }
  function or(): Node {
    let a = and();
    while (peek() === "||") {
      p++;
      const b = and();
      a = { k: "bin", op: "||", a, b };
    }
    return a;
  }
  function and(): Node {
    let a = eq();
    while (peek() === "&&") {
      p++;
      const b = eq();
      a = { k: "bin", op: "&&", a, b };
    }
    return a;
  }
  function eq(): Node {
    const a = rel();
    const t = peek();
    if (t === "==" || t === "!=") {
      p++;
      const b = rel();
      return { k: "bin", op: t, a, b };
    }
    return a;
  }
  function rel(): Node {
    const a = sum();
    const t = peek();
    if (t === "<" || t === "<=" || t === ">" || t === ">=") {
      p++;
      const b = sum();
      return { k: "bin", op: t, a, b };
    }
    return a;
  }
  function sum(): Node {
    let a = product();
    for (;;) {
      const t = peek();
      if (t === "+" || t === "-") {
        p++;
        const b = product();
        a = { k: "bin", op: t, a, b };
      } else return a;
    }
  }
  function product(): Node {
    let a = unary();
    for (;;) {
      const t = peek();
      if (t === "*" || t === "/" || t === "%") {
        p++;
        const b = unary();
        a = { k: "bin", op: t, a, b };
      } else return a;
    }
  }
  function unary(): Node {
    const t = peek();
    if (t === "!" || t === "-") {
      p++;
      return { k: "un", op: t, a: unary() };
    }
    return primary();
  }
  function primary(): Node {
    const t = peek();
    if (t === "num") {
      const v = toks[p].v as bigint;
      p++;
      return { k: "num", v };
    }
    if (t === "(") {
      p++;
      const e = cond();
      expect(")");
      return e;
    }
    throw new SyntaxErr();
  }
  const e = cond();
  if (p !== toks.length) throw new SyntaxErr();
  return e;
}

function chk(v: bigint): bigint {
  if (v > MAXI || v < MINI) throw new EvalErr(3n);
  return v;
}

function evaluate(nd: Node): bigint {
  switch (nd.k) {
    case "num":
      return chk(nd.v);
    case "un": {
      const a = evaluate(nd.a);
      if (nd.op === "!") return a === 0n ? 1n : 0n;
      return chk(-a);
    }
    case "cond": {
      const c = evaluate(nd.c);
      return c !== 0n ? evaluate(nd.a) : evaluate(nd.b);
    }
    case "bin": {
      if (nd.op === "&&") {
        const a = evaluate(nd.a);
        if (a === 0n) return 0n;
        return evaluate(nd.b) !== 0n ? 1n : 0n;
      }
      if (nd.op === "||") {
        const a = evaluate(nd.a);
        if (a !== 0n) return 1n;
        return evaluate(nd.b) !== 0n ? 1n : 0n;
      }
      const a = evaluate(nd.a);
      const b = evaluate(nd.b);
      switch (nd.op) {
        case "+":
          return chk(a + b);
        case "-":
          return chk(a - b);
        case "*":
          return chk(a * b);
        case "/":
          if (b === 0n) throw new EvalErr(2n);
          return chk(a / b);
        case "%":
          if (b === 0n) throw new EvalErr(2n);
          chk(a / b);
          return a % b;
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
      throw new Error("unreachable");
    }
  }
}

export function eval_logic(s: bigint[]): bigint[] {
  const toks = tokenize(s);
  if (toks === null) return [1n, 0n];
  let tree: Node;
  try {
    tree = parse(toks);
  } catch (e) {
    if (e instanceof SyntaxErr) return [1n, 0n];
    throw e;
  }
  try {
    return [0n, evaluate(tree)];
  } catch (e) {
    if (e instanceof EvalErr) return [e.code, 0n];
    throw e;
  }
}
