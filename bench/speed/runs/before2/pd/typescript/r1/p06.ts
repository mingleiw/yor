class LErr {
  constructor(public code: number) {}
}
type Node = { k: 'int'; v: bigint } | { k: 'sym'; name: string } | { k: 'list'; items: Node[] };
type Env = { vars: Map<string, Val>; parent: Env | null };
type Fn = { kind: 'builtin'; name: string } | { kind: 'lambda'; params: string[]; body: Node; env: Env | null };
type Val = bigint | Fn;

const KW = new Set(['define', 'lambda', 'if', 'let', 'begin']);
const MIN = -(1n << 63n);
const MAX = (1n << 63n) - 1n;
const LIM = 10n ** 12n;

export function lisp_eval(src: bigint[]): bigint[] {
  const n = src.length;
  const chars = src.map((c) => Number(c));
  const top: Node[] = [];
  const stack: Node[][] = [top];
  const isDelim = (c: number) => c === 32 || c === 10 || c === 59 || c === 40 || c === 41;
  let i = 0;
  while (i < n) {
    const c = chars[i];
    if (c === 32 || c === 10) { i++; continue; }
    if (c === 59) { while (i < n && chars[i] !== 10) i++; continue; }
    if (c === 40) {
      const items: Node[] = [];
      stack[stack.length - 1].push({ k: 'list', items });
      stack.push(items);
      i++;
      continue;
    }
    if (c === 41) {
      if (stack.length === 1) return [-1n, BigInt(i)];
      stack.pop();
      i++;
      continue;
    }
    const start = i;
    while (i < n && !isDelim(chars[i])) i++;
    let tok = '';
    for (let j = start; j < i; j++) tok += String.fromCharCode(chars[j]);
    if (/^-?[0-9]+$/.test(tok)) {
      const v = BigInt(tok);
      if (v < -LIM || v > LIM) return [-1n, BigInt(start)];
      stack[stack.length - 1].push({ k: 'int', v });
    } else if (/^[a-z0-9+\-*\/<>=?!_]+$/.test(tok)) {
      stack[stack.length - 1].push({ k: 'sym', name: tok });
    } else {
      return [-1n, BigInt(start)];
    }
  }
  if (stack.length > 1) return [-1n, BigInt(n)];

  const out: bigint[] = [];
  const global = new Map<string, Val>();
  for (const b of ['+', '-', '*', '/', 'mod', '<', '=', 'print']) global.set(b, { kind: 'builtin', name: b });
  let depth = 0;
  let calls = 0;

  const isName = (nd: Node): boolean => nd.k === 'sym' && !KW.has(nd.name);
  const nameOf = (nd: Node): string => (nd as { k: 'sym'; name: string }).name;
  const lookup = (name: string, env: Env | null): Val => {
    for (let e = env; e !== null; e = e.parent) {
      const v = e.vars.get(name);
      if (v !== undefined) return v;
    }
    const g = global.get(name);
    if (g !== undefined) return g;
    throw new LErr(1);
  };
  const paramList = (nds: Node[]): string[] | null => {
    const seen = new Set<string>();
    const names: string[] = [];
    for (const it of nds) {
      if (!isName(it)) return null;
      const nm = nameOf(it);
      if (seen.has(nm)) return null;
      seen.add(nm);
      names.push(nm);
    }
    return names;
  };
  const chk = (v: bigint): bigint => {
    if (v < MIN || v > MAX) throw new LErr(5);
    return v;
  };

  const applyBuiltin = (nm: string, args: Val[]): Val => {
    const want = nm === 'print' ? [1] : nm === '-' ? [1, 2] : [2];
    if (!want.includes(args.length)) throw new LErr(3);
    const xs: bigint[] = [];
    for (const a of args) {
      if (typeof a !== 'bigint') throw new LErr(2);
      xs.push(a);
    }
    switch (nm) {
      case '+': return chk(xs[0] + xs[1]);
      case '*': return chk(xs[0] * xs[1]);
      case '-': return xs.length === 1 ? chk(-xs[0]) : chk(xs[0] - xs[1]);
      case '/':
        if (xs[1] === 0n) throw new LErr(4);
        return chk(xs[0] / xs[1]);
      case 'mod':
        if (xs[1] === 0n) throw new LErr(4);
        return xs[0] % xs[1];
      case '<': return xs[0] < xs[1] ? 1n : 0n;
      case '=': return xs[0] === xs[1] ? 1n : 0n;
      case 'print':
        if (out.length >= 30) throw new LErr(9);
        out.push(xs[0]);
        return xs[0];
    }
    throw new LErr(2);
  };

  type Frame =
    | { t: 'if'; items: Node[]; env: Env | null }
    | { t: 'let'; names: string[]; exprs: Node[]; idx: number; vals: Val[]; env: Env | null; body: Node }
    | { t: 'begin'; items: Node[]; idx: number; env: Env | null }
    | { t: 'call'; items: Node[]; idx: number; vals: Val[]; env: Env | null }
    | { t: 'ret' };

  // Iterative evaluator (explicit continuation stack) so deep nesting never overflows the JS stack.
  const ev = (node0: Node, env0: Env | null): Val => {
    const k: Frame[] = [];
    let evalMode = true;
    let nd: Node = node0;
    let env: Env | null = env0;
    let val: Val = 0n;
    for (;;) {
      if (evalMode) {
        if (nd.k === 'int') { val = nd.v; evalMode = false; continue; }
        if (nd.k === 'sym') {
          if (KW.has(nd.name)) throw new LErr(6);
          val = lookup(nd.name, env);
          evalMode = false;
          continue;
        }
        const items: Node[] = nd.items;
        if (items.length === 0) throw new LErr(6);
        const head = items[0];
        if (head.k === 'sym' && KW.has(head.name)) {
          switch (head.name) {
            case 'lambda': {
              if (items.length !== 3 || items[1].k !== 'list') throw new LErr(6);
              const ps = paramList((items[1] as { k: 'list'; items: Node[] }).items);
              if (ps === null) throw new LErr(6);
              val = { kind: 'lambda', params: ps, body: items[2], env };
              evalMode = false;
              continue;
            }
            case 'if': {
              if (items.length !== 4) throw new LErr(6);
              k.push({ t: 'if', items, env });
              nd = items[1];
              continue;
            }
            case 'let': {
              if (items.length !== 3 || items[1].k !== 'list') throw new LErr(6);
              const binds = (items[1] as { k: 'list'; items: Node[] }).items;
              const seen = new Set<string>();
              const names: string[] = [];
              const exprs: Node[] = [];
              for (const b of binds) {
                if (b.k !== 'list' || b.items.length !== 2 || !isName(b.items[0])) throw new LErr(6);
                const nm = nameOf(b.items[0]);
                if (seen.has(nm)) throw new LErr(6);
                seen.add(nm);
                names.push(nm);
                exprs.push(b.items[1]);
              }
              if (names.length === 0) {
                env = { vars: new Map<string, Val>(), parent: env };
                nd = items[2];
                continue;
              }
              k.push({ t: 'let', names, exprs, idx: 0, vals: [], env, body: items[2] });
              nd = exprs[0];
              continue;
            }
            case 'begin': {
              if (items.length < 2) throw new LErr(6);
              k.push({ t: 'begin', items, idx: 2, env });
              nd = items[1];
              continue;
            }
            default:
              throw new LErr(6); // define not at top level
          }
        }
        k.push({ t: 'call', items, idx: 1, vals: [], env });
        nd = head;
        continue;
      }
      // return mode
      if (k.length === 0) return val;
      const f = k[k.length - 1];
      switch (f.t) {
        case 'ret':
          k.pop();
          depth--;
          continue;
        case 'if':
          k.pop();
          if (typeof val !== 'bigint') throw new LErr(2);
          nd = val !== 0n ? f.items[2] : f.items[3];
          env = f.env;
          evalMode = true;
          continue;
        case 'let': {
          f.vals.push(val);
          f.idx++;
          if (f.idx < f.exprs.length) {
            nd = f.exprs[f.idx];
            env = f.env;
            evalMode = true;
            continue;
          }
          k.pop();
          const vars = new Map<string, Val>();
          f.names.forEach((nm, j) => vars.set(nm, f.vals[j]));
          nd = f.body;
          env = { vars, parent: f.env };
          evalMode = true;
          continue;
        }
        case 'begin':
          if (f.idx < f.items.length) {
            nd = f.items[f.idx++];
            env = f.env;
            evalMode = true;
            continue;
          }
          k.pop();
          continue;
        case 'call': {
          f.vals.push(val);
          if (f.idx < f.items.length) {
            nd = f.items[f.idx++];
            env = f.env;
            evalMode = true;
            continue;
          }
          k.pop();
          const fn = f.vals[0];
          const args = f.vals.slice(1);
          if (typeof fn === 'bigint') throw new LErr(2);
          if (fn.kind === 'builtin') {
            val = applyBuiltin(fn.name, args);
            continue;
          }
          if (args.length !== fn.params.length) throw new LErr(3);
          if (depth >= 100) throw new LErr(7);
          if (calls >= 2000) throw new LErr(8);
          calls++;
          depth++;
          const vars = new Map<string, Val>();
          fn.params.forEach((p, j) => vars.set(p, args[j]));
          k.push({ t: 'ret' });
          nd = fn.body;
          env = { vars, parent: fn.env };
          evalMode = true;
          continue;
        }
      }
    }
  };

  try {
    for (const form of top) {
      if (form.k === 'list' && form.items.length > 0 && form.items[0].k === 'sym' && form.items[0].name === 'define') {
        const it = form.items;
        if (it.length !== 3) throw new LErr(6);
        if (isName(it[1])) {
          const v = ev(it[2], null);
          global.set(nameOf(it[1]), v);
        } else if (it[1].k === 'list') {
          const sig = it[1].items;
          if (sig.length === 0 || !isName(sig[0])) throw new LErr(6);
          const ps = paramList(sig.slice(1));
          if (ps === null) throw new LErr(6);
          global.set(nameOf(sig[0]), { kind: 'lambda', params: ps, body: it[2], env: null });
        } else {
          throw new LErr(6);
        }
      } else {
        ev(form, null);
      }
    }
  } catch (e) {
    if (e instanceof LErr) return [BigInt(e.code), ...out];
    throw e;
  }
  return [0n, ...out];
}
