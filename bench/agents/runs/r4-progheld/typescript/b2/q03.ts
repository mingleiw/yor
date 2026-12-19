type Entry = { v: bigint; d: bigint | null };
const LIM = 1000000000000n;

function parseNum(s: string, lo: bigint, hi: bigint): bigint | null {
  if (!/^-?[0-9]+$/.test(s)) return null;
  const n = BigInt(s);
  if (n < lo || n > hi) return null;
  return n;
}

function isKey(s: string): boolean {
  return /^[a-z]{1,8}$/.test(s);
}

export function kv_store(script: bigint[]): bigint[] {
  let s = "";
  for (const c of script) s += String.fromCharCode(Number(c));
  const lines = s.split("\n");
  let store = new Map<string, Entry>();
  const stack: Map<string, Entry>[] = [];
  let clock = 0n;
  const out: bigint[] = [];

  const live = (k: string): Entry | undefined => {
    const e = store.get(k);
    if (e === undefined) return undefined;
    if (e.d === null || e.d > clock) return e;
    return undefined;
  };

  const exec = (w: string[]): [bigint, bigint] => {
    const BAD: [bigint, bigint] = [4n, 0n];
    const cmd = w[0];
    const args = w.slice(1);
    switch (cmd) {
      case "SET": {
        if (args.length !== 2 || !isKey(args[0])) return BAD;
        const n = parseNum(args[1], -LIM, LIM);
        if (n === null) return BAD;
        store.set(args[0], { v: n, d: null });
        return [0n, 0n];
      }
      case "GET": {
        if (args.length !== 1 || !isKey(args[0])) return BAD;
        const e = live(args[0]);
        return e ? [0n, e.v] : [1n, 0n];
      }
      case "DEL": {
        if (args.length !== 1 || !isKey(args[0])) return BAD;
        const e = live(args[0]);
        if (!e) return [1n, 0n];
        store.delete(args[0]);
        return [0n, e.v];
      }
      case "INCR": {
        if ((args.length !== 1 && args.length !== 2) || !isKey(args[0])) return BAD;
        let n = 1n;
        if (args.length === 2) {
          const p = parseNum(args[1], -LIM, LIM);
          if (p === null) return BAD;
          n = p;
        }
        const e = live(args[0]);
        const nv = (e ? e.v : 0n) + n;
        if (nv < -LIM || nv > LIM) return [2n, 0n];
        store.set(args[0], { v: nv, d: e ? e.d : null });
        return [0n, nv];
      }
      case "RENAME": {
        if (args.length !== 2 || !isKey(args[0]) || !isKey(args[1])) return BAD;
        const e = live(args[0]);
        if (!e) return [1n, 0n];
        if (args[0] !== args[1]) {
          store.set(args[1], { v: e.v, d: e.d });
          store.delete(args[0]);
        }
        return [0n, e.v];
      }
      case "EXPIRE": {
        if (args.length !== 2 || !isKey(args[0])) return BAD;
        const t = parseNum(args[1], 1n, LIM);
        if (t === null) return BAD;
        const e = live(args[0]);
        if (!e) return [1n, 0n];
        store.set(args[0], { v: e.v, d: clock + t });
        return [0n, clock + t];
      }
      case "TTL": {
        if (args.length !== 1 || !isKey(args[0])) return BAD;
        const e = live(args[0]);
        if (!e) return [1n, 0n];
        if (e.d === null) return [0n, -1n];
        return [0n, e.d - clock];
      }
      case "TICK": {
        if (args.length !== 1) return BAD;
        const n = parseNum(args[0], 0n, LIM);
        if (n === null) return BAD;
        clock += n;
        return [0n, clock];
      }
      case "COUNT": {
        if (args.length !== 1) return BAD;
        const n = parseNum(args[0], -LIM, LIM);
        if (n === null) return BAD;
        let c = 0n;
        for (const k of store.keys()) {
          const e = live(k);
          if (e && e.v === n) c++;
        }
        return [0n, c];
      }
      case "SUMPRE": {
        if (args.length !== 1 || !isKey(args[0])) return BAD;
        let sum = 0n;
        for (const k of store.keys()) {
          if (!k.startsWith(args[0])) continue;
          const e = live(k);
          if (e) sum += e.v;
        }
        return [0n, sum];
      }
      case "KEYS": {
        if (args.length !== 0) return BAD;
        return [0n, countLive()];
      }
      case "BEGIN": {
        if (args.length !== 0) return BAD;
        if (stack.length >= 5) return [5n, 0n];
        stack.push(new Map(store));
        return [0n, BigInt(stack.length)];
      }
      case "COMMIT": {
        if (args.length !== 0) return BAD;
        if (stack.length === 0) return [3n, 0n];
        stack.pop();
        return [0n, BigInt(stack.length)];
      }
      case "ROLLBACK": {
        if (args.length !== 0) return BAD;
        if (stack.length === 0) return [3n, 0n];
        store = stack.pop() as Map<string, Entry>;
        return [0n, BigInt(stack.length)];
      }
      default:
        return BAD;
    }
  };

  const countLive = (): bigint => {
    let c = 0n;
    for (const k of store.keys()) if (live(k)) c++;
    return c;
  };

  for (const line of lines) {
    const w = line.split(" ").filter((x) => x.length > 0);
    if (w.length === 0) continue;
    const r = exec(w);
    out.push(r[0], r[1]);
  }
  out.push(countLive(), BigInt(stack.length));
  return out;
}
