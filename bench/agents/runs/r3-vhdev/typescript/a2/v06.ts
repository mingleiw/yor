type Node =
  | { k: "num"; v: bigint }
  | { k: "un"; op: string; e: Node }
  | { k: "bin"; op: string; l: Node; r: Node }
  | { k: "cond"; c: Node; t: Node; f: Node };

class EvalErr {
  constructor(public code: bigint) {}
}

const MIN = -(1n << 63n);
const MAX = (1n << 63n) - 1n;

function tokenize(s: bigint[]): string[] | null {
  const toks: string[] = [];
  let i = 0;
  const n = s.length;
  const ch = (j: number): string => (j < n && s[j] >= 0n && s[j] <= 127n ? String.fromCharCode(Number(s[j])) : "\u0000");
  while (i < n) {
    if (s[i] < 0n || s[i] > 127n) return null;
    const c = ch(i);
    if (c === " ") { i++; continue; }
    if (c >= "0" && c <= "9") {
      let j = i;
      while (j < n && ch(j) >= "0" && ch(j) <= "9") j++;
      let str = "";
      for (let q = i; q < j; q++) str += ch(q);
      toks.push(str);
      i = j;
      continue;
    }
    const two = c + ch(i + 1);
    if (["||", "&&", "==", "!=", "<=", ">="].includes(two)) { toks.push(two); i += 2; continue; }
    if ("<>+-*/%!?:()".includes(c)) { toks.push(c); i++; continue; }
    return null;
  }
  return toks;
}

class SyntaxErr {}

function parse(toks: string[]): Node | null {
  let p = 0;
  const peek = (): string | undefined => toks[p];
  const fail = (): never => { throw new SyntaxErr(); };
  const isNum = (t: string | undefined): boolean => t !== undefined && t[0] >= "0" && t[0] <= "9";

  function cond(): Node {
    const c = or();
    if (peek() === "?") {
      p++;
      const t = cond();
      if (peek() !== ":") fail();
      p++;
      const f = cond();
      return { k: "cond", c, t, f };
    }
    return c;
  }
  function or(): Node {
    let l = and();
    while (peek() === "||") { p++; const r = and(); l = { k: "bin", op: "||", l, r }; }
    return l;
  }
  function and(): Node {
    let l = eq();
    while (peek() === "&&") { p++; const r = eq(); l = { k: "bin", op: "&&", l, r }; }
    return l;
  }
  function eq(): Node {
    const l = rel();
    const t = peek();
    if (t === "==" || t === "!=") { p++; const r = rel(); return { k: "bin", op: t, l, r }; }
    return l;
  }
  function rel(): Node {
    const l = sum();
    const t = peek();
    if (t === "<" || t === "<=" || t === ">" || t === ">=") { p++; const r = sum(); return { k: "bin", op: t, l, r }; }
    return l;
  }
  function sum(): Node {
    let l = product();
    for (;;) {
      const t = peek();
      if (t === "+" || t === "-") { p++; const r = product(); l = { k: "bin", op: t, l, r }; } else break;
    }
    return l;
  }
  function product(): Node {
    let l = unary();
    for (;;) {
      const t = peek();
      if (t === "*" || t === "/" || t === "%") { p++; const r = unary(); l = { k: "bin", op: t, l, r }; } else break;
    }
    return l;
  }
  function unary(): Node {
    const t = peek();
    if (t === "!" || t === "-") { p++; const e = unary(); return { k: "un", op: t, e }; }
    return primary();
  }
  function primary(): Node {
    const t = peek();
    if (isNum(t)) { p++; return { k: "num", v: BigInt(t as string) }; }
    if (t === "(") {
      p++;
      const e = cond();
      if (peek() !== ")") fail();
      p++;
      return e;
    }
    return fail();
  }
  try {
    const e = cond();
    if (p !== toks.length) return null;
    return e;
  } catch (e) {
    if (e instanceof SyntaxErr) return null;
    throw e;
  }
}

function chk(v: bigint): bigint {
  if (v < MIN || v > MAX) throw new EvalErr(3n);
  return v;
}

function ev(n: Node): bigint {
  switch (n.k) {
    case "num":
      return chk(n.v);
    case "un": {
      const v = ev(n.e);
      if (n.op === "!") return v === 0n ? 1n : 0n;
      return chk(-v);
    }
    case "cond":
      return ev(n.c) !== 0n ? ev(n.t) : ev(n.f);
    case "bin": {
      if (n.op === "&&") {
        if (ev(n.l) === 0n) return 0n;
        return ev(n.r) !== 0n ? 1n : 0n;
      }
      if (n.op === "||") {
        if (ev(n.l) !== 0n) return 1n;
        return ev(n.r) !== 0n ? 1n : 0n;
      }
      const a = ev(n.l);
      const b = ev(n.r);
      switch (n.op) {
        case "==": return a === b ? 1n : 0n;
        case "!=": return a !== b ? 1n : 0n;
        case "<": return a < b ? 1n : 0n;
        case "<=": return a <= b ? 1n : 0n;
        case ">": return a > b ? 1n : 0n;
        case ">=": return a >= b ? 1n : 0n;
        case "+": return chk(a + b);
        case "-": return chk(a - b);
        case "*": return chk(a * b);
        case "/":
          if (b === 0n) throw new EvalErr(2n);
          return chk(a / b);
        case "%":
          if (b === 0n) throw new EvalErr(2n);
          chk(a / b);
          return a % b;
      }
      throw new Error("bad op " + n.op);
    }
  }
}

export function eval_logic(s: bigint[]): bigint[] {
  const toks = tokenize(s);
  if (toks === null || toks.length === 0) return [1n, 0n];
  const ast = parse(toks);
  if (ast === null) return [1n, 0n];
  try {
    return [0n, ev(ast)];
  } catch (e) {
    if (e instanceof EvalErr) return [e.code, 0n];
    throw e;
  }
}
