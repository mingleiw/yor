type LNode =
  | { k: 0; v: bigint }
  | { k: 1; name: string }
  | { k: 2; items: LNode[] };

interface Scope { vars: Map<string, Val>; parent: Scope | null }
type Builtin = { b: string };
type Lambda = { params: string[]; body: LNode; env: Scope | null };
type Fn = Builtin | Lambda;
type Val = bigint | Fn;

class LErr {
  code: number;
  constructor(code: number) { this.code = code; }
}

const KEYWORDS = new Set<string>(['define', 'lambda', 'if', 'let', 'begin']);
const SYMRE = /^[a-z0-9+\-*/<>=?!_]+$/;
const INTRE = /^-?[0-9]+$/;
const MIN64 = -(1n << 63n);
const MAX64 = (1n << 63n) - 1n;
const LIT = 10n ** 12n;

function isName(x: LNode): x is { k: 1; name: string } {
  return x.k === 1 && !KEYWORDS.has(x.name);
}

function nameList(items: LNode[]): string[] {
  const names: string[] = [];
  for (const it of items) {
    if (!isName(it)) throw new LErr(6);
    if (names.includes(it.name)) throw new LErr(6);
    names.push(it.name);
  }
  return names;
}

export function lisp_eval(src: bigint[]): bigint[] {
  const s = src.map((c) => String.fromCharCode(Number(c))).join('');
  const n = s.length;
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
      stack[stack.length - 1].push({ k: 2, items });
      i++;
      continue;
    }
    const st = i;
    while (i < n && s[i] !== ' ' && s[i] !== '\n' && s[i] !== ';' && s[i] !== '(' && s[i] !== ')') i++;
    const tok = s.slice(st, i);
    if (INTRE.test(tok)) {
      const v = BigInt(tok);
      if (v < -LIT || v > LIT) return [-1n, BigInt(st)];
      stack[stack.length - 1].push({ k: 0, v });
    } else if (SYMRE.test(tok)) {
      stack[stack.length - 1].push({ k: 1, name: tok });
    } else {
      return [-1n, BigInt(st)];
    }
  }
  if (stack.length > 1) return [-1n, BigInt(n)];
  const program = stack[0];

  const printed: bigint[] = [];
  const global = new Map<string, Val>();
  for (const b of ['+', '-', '*', '/', 'mod', '<', '=', 'print']) global.set(b, { b });
  let inProgress = 0;
  let made = 0;

  const chk = (v: bigint): bigint => {
    if (v < MIN64 || v > MAX64) throw new LErr(5);
    return v;
  };

  function builtin(name: string, args: Val[]): Val {
    const na = args.length;
    const arityOk = name === '-' ? (na === 1 || na === 2) : name === 'print' ? na === 1 : na === 2;
    if (!arityOk) throw new LErr(3);
    const xs: bigint[] = [];
    for (const a of args) {
      if (typeof a !== 'bigint') throw new LErr(2);
      xs.push(a);
    }
    const x = xs[0];
    const y = xs.length > 1 ? xs[1] : 0n;
    switch (name) {
      case '+': return chk(x + y);
      case '-': return xs.length === 1 ? chk(-x) : chk(x - y);
      case '*': return chk(x * y);
      case '/':
        if (y === 0n) throw new LErr(4);
        return chk(x / y);
      case 'mod':
        if (y === 0n) throw new LErr(4);
        return x % y;
      case '<': return x < y ? 1n : 0n;
      case '=': return x === y ? 1n : 0n;
      case 'print':
        if (printed.length >= 30) throw new LErr(9);
        printed.push(x);
        return x;
    }
    throw new LErr(2);
  }

  function lookup(name: string, env: Scope | null): Val {
    for (let sc = env; sc !== null; sc = sc.parent) {
      const v = sc.vars.get(name);
      if (v !== undefined) return v;
    }
    const g = global.get(name);
    if (g !== undefined) return g;
    throw new LErr(1);
  }

  type K =
    | { t: 0; items: LNode[]; env: Scope | null }
    | { t: 1; items: LNode[]; env: Scope | null; binds: LNode[][]; names: string[]; vals: Val[] }
    | { t: 2; items: LNode[]; env: Scope | null; idx: number }
    | { t: 3; items: LNode[]; env: Scope | null; vals: Val[] }
    | { t: 4 };

  // Explicit-stack evaluator (no JS recursion, so deep nesting cannot overflow the JS stack).
  function ev(x0: LNode, env0: Scope | null): Val {
    const ks: K[] = [];
    let evaluating = true;
    let x: LNode = x0;
    let env: Scope | null = env0;
    let val: Val = 0n;
    for (;;) {
      if (evaluating) {
        if (x.k === 0) { val = x.v; evaluating = false; continue; }
        if (x.k === 1) {
          if (KEYWORDS.has(x.name)) throw new LErr(6);
          val = lookup(x.name, env);
          evaluating = false;
          continue;
        }
        const it = x.items;
        if (it.length === 0) throw new LErr(6);
        const h = it[0];
        if (h.k === 1 && KEYWORDS.has(h.name)) {
          if (h.name === 'define') throw new LErr(6);
          if (h.name === 'lambda') {
            if (it.length !== 3) throw new LErr(6);
            const pl = it[1];
            if (pl.k !== 2) throw new LErr(6);
            const params = nameList(pl.items);
            val = { params, body: it[2], env };
            evaluating = false;
            continue;
          }
          if (h.name === 'if') {
            if (it.length !== 4) throw new LErr(6);
            ks.push({ t: 0, items: it, env });
            x = it[1];
            continue;
          }
          if (h.name === 'let') {
            if (it.length !== 3) throw new LErr(6);
            const bl = it[1];
            if (bl.k !== 2) throw new LErr(6);
            const names: string[] = [];
            const binds: LNode[][] = [];
            for (const b of bl.items) {
              if (b.k !== 2 || b.items.length !== 2) throw new LErr(6);
              const nm = b.items[0];
              if (!isName(nm)) throw new LErr(6);
              if (names.includes(nm.name)) throw new LErr(6);
              names.push(nm.name);
              binds.push(b.items);
            }
            if (binds.length === 0) {
              env = { vars: new Map<string, Val>(), parent: env };
              x = it[2];
              continue;
            }
            ks.push({ t: 1, items: it, env, binds, names, vals: [] });
            x = binds[0][1];
            continue;
          }
          // begin
          if (it.length < 2) throw new LErr(6);
          ks.push({ t: 2, items: it, env, idx: 2 });
          x = it[1];
          continue;
        }
        ks.push({ t: 3, items: it, env, vals: [] });
        x = h;
        continue;
      }
      const k = ks.pop();
      if (k === undefined) return val;
      switch (k.t) {
        case 0:
          if (typeof val !== 'bigint') throw new LErr(2);
          x = val !== 0n ? k.items[2] : k.items[3];
          env = k.env;
          evaluating = true;
          break;
        case 1:
          k.vals.push(val);
          if (k.vals.length < k.binds.length) {
            ks.push(k);
            x = k.binds[k.vals.length][1];
            env = k.env;
          } else {
            const vars = new Map<string, Val>();
            for (let j = 0; j < k.names.length; j++) vars.set(k.names[j], k.vals[j]);
            env = { vars, parent: k.env };
            x = k.items[2];
          }
          evaluating = true;
          break;
        case 2:
          if (k.idx < k.items.length) {
            x = k.items[k.idx];
            k.idx++;
            ks.push(k);
            env = k.env;
            evaluating = true;
          }
          break;
        case 3:
          k.vals.push(val);
          if (k.vals.length < k.items.length) {
            ks.push(k);
            x = k.items[k.vals.length];
            env = k.env;
            evaluating = true;
          } else {
            const f = k.vals[0];
            const args = k.vals.slice(1);
            if (typeof f === 'bigint') throw new LErr(2);
            if ('b' in f) {
              val = builtin(f.b, args);
            } else {
              if (args.length !== f.params.length) throw new LErr(3);
              if (inProgress >= 100) throw new LErr(7);
              if (made >= 2000) throw new LErr(8);
              made++;
              inProgress++;
              const vars = new Map<string, Val>();
              for (let j = 0; j < args.length; j++) vars.set(f.params[j], args[j]);
              ks.push({ t: 4 });
              env = { vars, parent: f.env };
              x = f.body;
              evaluating = true;
            }
          }
          break;
        case 4:
          inProgress--;
          break;
      }
    }
  }

  try {
    for (const form of program) {
      if (form.k === 2 && form.items.length > 0 && form.items[0].k === 1 && form.items[0].name === 'define') {
        const it = form.items;
        if (it.length !== 3) throw new LErr(6);
        const tgt = it[1];
        if (isName(tgt)) {
          const v = ev(it[2], null);
          global.set(tgt.name, v);
        } else if (tgt.k === 2) {
          if (tgt.items.length === 0) throw new LErr(6);
          const nm = tgt.items[0];
          if (!isName(nm)) throw new LErr(6);
          const params = nameList(tgt.items.slice(1));
          global.set(nm.name, { params, body: it[2], env: null });
        } else {
          throw new LErr(6);
        }
      } else {
        ev(form, null);
      }
    }
  } catch (e) {
    if (e instanceof LErr) return [BigInt(e.code), ...printed];
    throw e;
  }
  return [0n, ...printed];
}
