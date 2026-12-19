type Node =
  | { kind: 'int'; v: bigint }
  | { kind: 'sym'; name: string }
  | { kind: 'list'; items: Node[] };
type Env = { vars: Map<string, Val>; parent: Env | null };
type Fn =
  | { kind: 'builtin'; name: string }
  | { kind: 'lambda'; params: string[]; body: Node; env: Env | null };
type Val = bigint | Fn;

class LispErr {
  constructor(public code: number) {}
}

const KW = new Set(['define', 'lambda', 'if', 'let', 'begin']);
const LIM = 1000000000000n;
const MIN64 = -(1n << 63n);
const MAX64 = (1n << 63n) - 1n;
const INT_RE = /^-?[0-9]+$/;
const SYM_RE = /^[a-z0-9+\-*\/<>=?!_]+$/;

function read(src: bigint[]): Node[] | number {
  const s = src.map((c) => String.fromCharCode(Number(c))).join('');
  const L = s.length;
  const stack: Node[][] = [[]];
  let i = 0;
  const isDelim = (c: string) => c === ' ' || c === '\n' || c === ';' || c === '(' || c === ')';
  while (i < L) {
    const c = s[i];
    if (c === ' ' || c === '\n') { i++; continue; }
    if (c === ';') {
      while (i < L && s[i] !== '\n') i++;
      continue;
    }
    if (c === '(') { stack.push([]); i++; continue; }
    if (c === ')') {
      if (stack.length === 1) return i;
      const items = stack.pop()!;
      stack[stack.length - 1].push({ kind: 'list', items });
      i++;
      continue;
    }
    let j = i;
    while (j < L && !isDelim(s[j])) j++;
    const tok = s.slice(i, j);
    if (INT_RE.test(tok)) {
      const v = BigInt(tok);
      if (v < -LIM || v > LIM) return i;
      stack[stack.length - 1].push({ kind: 'int', v });
    } else if (SYM_RE.test(tok)) {
      stack[stack.length - 1].push({ kind: 'sym', name: tok });
    } else return i;
    i = j;
  }
  if (stack.length !== 1) return L;
  return stack[0];
}

function isName(n: Node): n is { kind: 'sym'; name: string } {
  return n.kind === 'sym' && !KW.has(n.name);
}

function paramList(n: Node, skip: number): string[] | null {
  if (n.kind !== 'list') return null;
  const out: string[] = [];
  const seen = new Set<string>();
  for (let k = skip; k < n.items.length; k++) {
    const p = n.items[k];
    if (!isName(p)) return null;
    if (seen.has(p.name)) return null;
    seen.add(p.name);
    out.push(p.name);
  }
  return out;
}

export function lisp_eval(src: bigint[]): bigint[] {
  const prog = read(src);
  if (typeof prog === 'number') return [-1n, BigInt(prog)];

  const globals = new Map<string, Val>();
  for (const b of ['+', '-', '*', '/', 'mod', '<', '=', 'print']) globals.set(b, { kind: 'builtin', name: b });
  const printed: bigint[] = [];
  let depth = 0;
  let calls = 0;

  const lookup = (name: string, env: Env | null): Val => {
    for (let e = env; e !== null; e = e.parent) {
      const v = e.vars.get(name);
      if (v !== undefined) return v;
    }
    const g = globals.get(name);
    if (g !== undefined) return g;
    throw new LispErr(1);
  };

  const chk = (v: bigint): bigint => {
    if (v < MIN64 || v > MAX64) throw new LispErr(5);
    return v;
  };

  const builtin = (name: string, args: Val[]): Val => {
    const n = args.length;
    if (name === '-') {
      if (n !== 1 && n !== 2) throw new LispErr(3);
    } else if (name === 'print') {
      if (n !== 1) throw new LispErr(3);
    } else if (n !== 2) throw new LispErr(3);
    const xs: bigint[] = [];
    for (const a of args) {
      if (typeof a !== 'bigint') throw new LispErr(2);
      xs.push(a);
    }
    switch (name) {
      case '+': return chk(xs[0] + xs[1]);
      case '*': return chk(xs[0] * xs[1]);
      case '-': return n === 1 ? chk(-xs[0]) : chk(xs[0] - xs[1]);
      case '/':
        if (xs[1] === 0n) throw new LispErr(4);
        return chk(xs[0] / xs[1]);
      case 'mod':
        if (xs[1] === 0n) throw new LispErr(4);
        return xs[0] - xs[1] * (xs[0] / xs[1]);
      case '<': return xs[0] < xs[1] ? 1n : 0n;
      case '=': return xs[0] === xs[1] ? 1n : 0n;
      case 'print':
        if (printed.length >= 30) throw new LispErr(9);
        printed.push(xs[0]);
        return xs[0];
    }
    throw new LispErr(6);
  };

  type K =
    | { t: 'if'; items: Node[]; env: Env | null }
    | { t: 'begin'; items: Node[]; idx: number; env: Env | null }
    | { t: 'let'; bl: Node[]; idx: number; env: Env | null; vars: Map<string, Val>; body: Node }
    | { t: 'call'; items: Node[]; idx: number; env: Env | null; vals: Val[] }
    | { t: 'ret' };

  // Explicit-stack evaluator: no JS recursion, so deep programs cannot overflow the host stack.
  const ev = (node0: Node, env0: Env | null): Val => {
    const ks: K[] = [];
    let node: Node = node0;
    let env: Env | null = env0;
    let val: Val = 0n;
    let evaluating = true;
    for (;;) {
      if (evaluating) {
        if (node.kind === 'int') { val = node.v; evaluating = false; continue; }
        if (node.kind === 'sym') {
          if (KW.has(node.name)) throw new LispErr(6);
          val = lookup(node.name, env);
          evaluating = false;
          continue;
        }
        const items = node.items;
        if (items.length === 0) throw new LispErr(6);
        const head = items[0];
        if (head.kind === 'sym' && KW.has(head.name)) {
          switch (head.name) {
            case 'lambda': {
              if (items.length !== 3) throw new LispErr(6);
              const ps = paramList(items[1], 0);
              if (ps === null) throw new LispErr(6);
              val = { kind: 'lambda', params: ps, body: items[2], env };
              evaluating = false;
              continue;
            }
            case 'if': {
              if (items.length !== 4) throw new LispErr(6);
              ks.push({ t: 'if', items, env });
              node = items[1];
              continue;
            }
            case 'let': {
              if (items.length !== 3) throw new LispErr(6);
              const bl = items[1];
              if (bl.kind !== 'list') throw new LispErr(6);
              const seen = new Set<string>();
              for (const b of bl.items) {
                if (b.kind !== 'list' || b.items.length !== 2) throw new LispErr(6);
                const nm = b.items[0];
                if (!isName(nm) || seen.has(nm.name)) throw new LispErr(6);
                seen.add(nm.name);
              }
              if (bl.items.length === 0) {
                env = { vars: new Map<string, Val>(), parent: env };
                node = items[2];
                continue;
              }
              ks.push({ t: 'let', bl: bl.items, idx: 0, env, vars: new Map<string, Val>(), body: items[2] });
              node = (bl.items[0] as { kind: 'list'; items: Node[] }).items[1];
              continue;
            }
            case 'begin': {
              if (items.length < 2) throw new LispErr(6);
              if (items.length > 2) ks.push({ t: 'begin', items, idx: 1, env });
              node = items[1];
              continue;
            }
          }
          throw new LispErr(6); // define (not at top level) or anything else
        }
        ks.push({ t: 'call', items, idx: 0, env, vals: [] });
        node = head;
        continue;
      }
      // returning val to the innermost continuation
      if (ks.length === 0) return val;
      const k = ks[ks.length - 1];
      switch (k.t) {
        case 'ret':
          ks.pop();
          depth--;
          break;
        case 'if':
          ks.pop();
          if (typeof val !== 'bigint') throw new LispErr(2);
          node = val !== 0n ? k.items[2] : k.items[3];
          env = k.env;
          evaluating = true;
          break;
        case 'begin':
          k.idx++;
          if (k.idx === k.items.length - 1) ks.pop();
          node = k.items[k.idx];
          env = k.env;
          evaluating = true;
          break;
        case 'let': {
          const bi = (k.bl[k.idx] as { kind: 'list'; items: Node[] }).items;
          k.vars.set((bi[0] as { kind: 'sym'; name: string }).name, val);
          k.idx++;
          if (k.idx < k.bl.length) {
            node = (k.bl[k.idx] as { kind: 'list'; items: Node[] }).items[1];
            env = k.env;
          } else {
            ks.pop();
            env = { vars: k.vars, parent: k.env };
            node = k.body;
          }
          evaluating = true;
          break;
        }
        case 'call': {
          k.vals.push(val);
          k.idx++;
          if (k.idx < k.items.length) {
            node = k.items[k.idx];
            env = k.env;
            evaluating = true;
            break;
          }
          ks.pop();
          const f = k.vals[0];
          const args = k.vals.slice(1);
          if (typeof f === 'bigint') throw new LispErr(2);
          if (f.kind === 'builtin') {
            val = builtin(f.name, args);
            break;
          }
          if (args.length !== f.params.length) throw new LispErr(3);
          if (depth >= 100) throw new LispErr(7);
          if (calls >= 2000) throw new LispErr(8);
          calls++;
          depth++;
          ks.push({ t: 'ret' });
          const vars = new Map<string, Val>();
          for (let j = 0; j < args.length; j++) vars.set(f.params[j], args[j]);
          env = { vars, parent: f.env };
          node = f.body;
          evaluating = true;
          break;
        }
      }
    }
  };

  try {
    for (const form of prog) {
      if (form.kind === 'list' && form.items.length > 0 && form.items[0].kind === 'sym' && form.items[0].name === 'define') {
        const it = form.items;
        if (it.length !== 3) throw new LispErr(6);
        const target = it[1];
        if (isName(target)) {
          const v = ev(it[2], null);
          globals.set(target.name, v);
        } else if (target.kind === 'list' && target.items.length >= 1 && isName(target.items[0])) {
          const ps = paramList(target, 1);
          if (ps === null) throw new LispErr(6);
          globals.set((target.items[0] as { kind: 'sym'; name: string }).name, { kind: 'lambda', params: ps, body: it[2], env: null });
        } else throw new LispErr(6);
      } else {
        ev(form, null);
      }
    }
  } catch (e) {
    if (e instanceof LispErr) return [BigInt(e.code), ...printed];
    throw e;
  }
  return [0n, ...printed];
}
