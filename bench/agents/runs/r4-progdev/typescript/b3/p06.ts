type LNode =
  | { kind: 'int'; v: bigint }
  | { kind: 'sym'; name: string }
  | { kind: 'list'; items: LNode[] };
interface Scope { vars: Map<string, Val>; parent: Scope | null; }
type Fn =
  | { kind: 'builtin'; name: string }
  | { kind: 'lambda'; params: string[]; body: LNode; scope: Scope | null };
type Val = bigint | Fn;

class LispErr {
  constructor(public code: number) {}
}

const KEYWORDS = new Set(['define', 'lambda', 'if', 'let', 'begin']);
const SYMCHARS = 'abcdefghijklmnopqrstuvwxyz0123456789+-*/<>=?!_';
const MIN64 = -(1n << 63n);
const MAX64 = (1n << 63n) - 1n;
const LIT = 10n ** 12n;

export function lisp_eval(src: bigint[]): bigint[] {
  const s = src.map(c => String.fromCharCode(Number(c))).join('');
  const n = s.length;
  // ---- reader ----
  const stack: LNode[][] = [[]];
  let i = 0;
  while (i < n) {
    const c = s[i];
    if (c === ' ' || c === '\n') { i++; continue; }
    if (c === ';') { while (i < n && s[i] !== '\n') i++; continue; }
    if (c === '(') { stack.push([]); i++; continue; }
    if (c === ')') {
      if (stack.length === 1) return [-1n, BigInt(i)];
      const items = stack.pop()!;
      stack[stack.length - 1].push({ kind: 'list', items });
      i++;
      continue;
    }
    const st = i;
    while (i < n && !' \n;()'.includes(s[i])) i++;
    const tok = s.slice(st, i);
    if (/^-?[0-9]+$/.test(tok)) {
      const v = BigInt(tok);
      if (v < -LIT || v > LIT) return [-1n, BigInt(st)];
      stack[stack.length - 1].push({ kind: 'int', v });
    } else {
      for (const ch of tok) if (!SYMCHARS.includes(ch)) return [-1n, BigInt(st)];
      stack[stack.length - 1].push({ kind: 'sym', name: tok });
    }
  }
  if (stack.length > 1) return [-1n, BigInt(n)];
  const forms = stack[0];

  // ---- evaluator ----
  const global = new Map<string, Val>();
  for (const b of ['+', '-', '*', '/', 'mod', '<', '=', 'print']) global.set(b, { kind: 'builtin', name: b });
  const printed: bigint[] = [];
  let depth = 0;
  let total = 0;

  const isName = (x: LNode): x is { kind: 'sym'; name: string } => x.kind === 'sym' && !KEYWORDS.has(x.name);
  const nameList = (xs: LNode[]): string[] | null => {
    const out: string[] = [];
    for (const x of xs) {
      if (!isName(x)) return null;
      if (out.includes(x.name)) return null;
      out.push(x.name);
    }
    return out;
  };
  const err = (code: number): never => { throw new LispErr(code); };
  const chk = (v: bigint): bigint => (v < MIN64 || v > MAX64 ? err(5) : v);

  const lookup = (name: string, scope: Scope | null): Val => {
    for (let sc = scope; sc !== null; sc = sc.parent) {
      const v = sc.vars.get(name);
      if (v !== undefined) return v;
    }
    const g = global.get(name);
    if (g === undefined) return err(1);
    return g;
  };

  const apply = (f: Val, args: Val[]): Val => {
    if (typeof f === 'bigint') return err(2);
    if (f.kind === 'lambda') {
      if (args.length !== f.params.length) return err(3);
      if (depth >= 100) return err(7);
      if (total >= 2000) return err(8);
      total++;
      const vars = new Map<string, Val>();
      f.params.forEach((p, k) => vars.set(p, args[k]));
      depth++;
      const r = ev(f.body, { vars, parent: f.scope });
      depth--;
      return r;
    }
    const name = f.name;
    if (name === '-') {
      if (args.length !== 1 && args.length !== 2) return err(3);
    } else if (name === 'print') {
      if (args.length !== 1) return err(3);
    } else if (args.length !== 2) return err(3);
    const xs: bigint[] = [];
    for (const a of args) { if (typeof a !== 'bigint') return err(2); xs.push(a); }
    switch (name) {
      case '+': return chk(xs[0] + xs[1]);
      case '*': return chk(xs[0] * xs[1]);
      case '-': return xs.length === 1 ? chk(-xs[0]) : chk(xs[0] - xs[1]);
      case '/': if (xs[1] === 0n) return err(4); return chk(xs[0] / xs[1]);
      case 'mod': if (xs[1] === 0n) return err(4); return xs[0] % xs[1];
      case '<': return xs[0] < xs[1] ? 1n : 0n;
      case '=': return xs[0] === xs[1] ? 1n : 0n;
      case 'print':
        if (printed.length >= 30) return err(9);
        printed.push(xs[0]);
        return xs[0];
    }
    return err(2);
  };

  const ev = (node: LNode, scope: Scope | null): Val => {
    if (node.kind === 'int') return node.v;
    if (node.kind === 'sym') {
      if (KEYWORDS.has(node.name)) return err(6);
      return lookup(node.name, scope);
    }
    const items = node.items;
    if (items.length === 0) return err(6);
    const head = items[0];
    if (head.kind === 'sym' && KEYWORDS.has(head.name)) {
      switch (head.name) {
        case 'define': return err(6);
        case 'lambda': {
          if (items.length !== 3) return err(6);
          const ps = items[1];
          if (ps.kind !== 'list') return err(6);
          const params = nameList(ps.items);
          if (params === null) return err(6);
          return { kind: 'lambda', params, body: items[2], scope };
        }
        case 'if': {
          if (items.length !== 4) return err(6);
          const c = ev(items[1], scope);
          if (typeof c !== 'bigint') return err(2);
          return ev(c !== 0n ? items[2] : items[3], scope);
        }
        case 'let': {
          if (items.length !== 3) return err(6);
          const bs = items[1];
          if (bs.kind !== 'list') return err(6);
          const names: string[] = [];
          for (const b of bs.items) {
            if (b.kind !== 'list' || b.items.length !== 2) return err(6);
            const nm = b.items[0];
            if (!isName(nm)) return err(6);
            if (names.includes(nm.name)) return err(6);
            names.push(nm.name);
          }
          const vars = new Map<string, Val>();
          bs.items.forEach((b, k) => {
            if (b.kind === 'list') vars.set(names[k], ev(b.items[1], scope));
          });
          return ev(items[2], { vars, parent: scope });
        }
        case 'begin': {
          if (items.length < 2) return err(6);
          let r: Val = 0n;
          for (let k = 1; k < items.length; k++) r = ev(items[k], scope);
          return r;
        }
      }
      return err(6);
    }
    const f = ev(head, scope);
    const args: Val[] = [];
    for (let k = 1; k < items.length; k++) args.push(ev(items[k], scope));
    return apply(f, args);
  };

  const topDefine = (items: LNode[]): void => {
    if (items.length !== 3) { err(6); return; }
    const t = items[1];
    if (isName(t)) {
      const v = ev(items[2], null);
      global.set(t.name, v);
      return;
    }
    if (t.kind === 'list' && t.items.length >= 1 && isName(t.items[0])) {
      const fname = (t.items[0] as { kind: 'sym'; name: string }).name;
      const params = nameList(t.items.slice(1));
      if (params === null) { err(6); return; }
      global.set(fname, { kind: 'lambda', params, body: items[2], scope: null });
      return;
    }
    err(6);
  };

  let code = 0;
  try {
    for (const f of forms) {
      if (f.kind === 'list' && f.items.length > 0 && f.items[0].kind === 'sym' && (f.items[0] as { name: string }).name === 'define') {
        topDefine(f.items);
      } else {
        ev(f, null);
      }
    }
  } catch (e) {
    if (e instanceof LispErr) code = e.code;
    else throw e;
  }
  return [BigInt(code), ...printed];
}
