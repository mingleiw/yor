type Entry = { v: bigint; d: bigint | null };

const LIM = 1000000000000n;

function isKey(s: string): boolean {
  return /^[a-z]{1,8}$/.test(s);
}

function parseNum(s: string, lo: bigint, hi: bigint): bigint | null {
  if (!/^-?[0-9]+$/.test(s)) return null;
  const n = BigInt(s);
  if (n < lo || n > hi) return null;
  return n;
}

export function kv_store(script: bigint[]): bigint[] {
  let text = "";
  for (const c of script) text += String.fromCharCode(Number(c));
  const lines = text.split("\n");
  let store = new Map<string, Entry>();
  const snaps: Map<string, Entry>[] = [];
  let clock = 0n;
  const out: bigint[] = [];

  const live = (k: string): Entry | null => {
    const e = store.get(k);
    if (e === undefined) return null;
    if (e.d === null || e.d > clock) return e;
    return null;
  };
  const liveCount = (): bigint => {
    let c = 0n;
    for (const k of store.keys()) if (live(k) !== null) c++;
    return c;
  };

  for (const line of lines) {
    const w = line.split(" ").filter((x) => x.length > 0);
    if (w.length === 0) continue;
    const cmd = w[0];
    const a = w.slice(1);
    let res: [bigint, bigint] | null = null; // null => invalid
    switch (cmd) {
      case "SET": {
        if (a.length !== 2 || !isKey(a[0])) break;
        const n = parseNum(a[1], -LIM, LIM);
        if (n === null) break;
        store.set(a[0], { v: n, d: null });
        res = [0n, 0n];
        break;
      }
      case "GET": {
        if (a.length !== 1 || !isKey(a[0])) break;
        const e = live(a[0]);
        res = e === null ? [1n, 0n] : [0n, e.v];
        break;
      }
      case "DEL": {
        if (a.length !== 1 || !isKey(a[0])) break;
        const e = live(a[0]);
        if (e === null) res = [1n, 0n];
        else {
          store.delete(a[0]);
          res = [0n, e.v];
        }
        break;
      }
      case "INCR": {
        if ((a.length !== 1 && a.length !== 2) || !isKey(a[0])) break;
        let n = 1n;
        if (a.length === 2) {
          const p = parseNum(a[1], -LIM, LIM);
          if (p === null) break;
          n = p;
        }
        const e = live(a[0]);
        const nv = (e === null ? 0n : e.v) + n;
        if (nv < -LIM || nv > LIM) {
          res = [2n, 0n];
          break;
        }
        store.set(a[0], { v: nv, d: e === null ? null : e.d });
        res = [0n, nv];
        break;
      }
      case "RENAME": {
        if (a.length !== 2 || !isKey(a[0]) || !isKey(a[1])) break;
        const e = live(a[0]);
        if (e === null) {
          res = [1n, 0n];
          break;
        }
        if (a[0] !== a[1]) {
          store.set(a[1], { v: e.v, d: e.d });
          store.delete(a[0]);
        }
        res = [0n, e.v];
        break;
      }
      case "EXPIRE": {
        if (a.length !== 2 || !isKey(a[0])) break;
        const t = parseNum(a[1], 1n, LIM);
        if (t === null) break;
        const e = live(a[0]);
        if (e === null) {
          res = [1n, 0n];
          break;
        }
        store.set(a[0], { v: e.v, d: clock + t });
        res = [0n, clock + t];
        break;
      }
      case "TTL": {
        if (a.length !== 1 || !isKey(a[0])) break;
        const e = live(a[0]);
        if (e === null) res = [1n, 0n];
        else if (e.d === null) res = [0n, -1n];
        else res = [0n, e.d - clock];
        break;
      }
      case "TICK": {
        if (a.length !== 1) break;
        const n = parseNum(a[0], 0n, LIM);
        if (n === null) break;
        clock += n;
        res = [0n, clock];
        break;
      }
      case "COUNT": {
        if (a.length !== 1) break;
        const n = parseNum(a[0], -LIM, LIM);
        if (n === null) break;
        let c = 0n;
        for (const k of store.keys()) {
          const e = live(k);
          if (e !== null && e.v === n) c++;
        }
        res = [0n, c];
        break;
      }
      case "SUMPRE": {
        if (a.length !== 1 || !isKey(a[0])) break;
        let s = 0n;
        for (const k of store.keys()) {
          const e = live(k);
          if (e !== null && k.startsWith(a[0])) s += e.v;
        }
        res = [0n, s];
        break;
      }
      case "KEYS": {
        if (a.length !== 0) break;
        res = [0n, liveCount()];
        break;
      }
      case "BEGIN": {
        if (a.length !== 0) break;
        if (snaps.length >= 5) {
          res = [5n, 0n];
          break;
        }
        const copy = new Map<string, Entry>();
        for (const [k, e] of store) copy.set(k, { v: e.v, d: e.d });
        snaps.push(copy);
        res = [0n, BigInt(snaps.length)];
        break;
      }
      case "COMMIT": {
        if (a.length !== 0) break;
        if (snaps.length === 0) {
          res = [3n, 0n];
          break;
        }
        snaps.pop();
        res = [0n, BigInt(snaps.length)];
        break;
      }
      case "ROLLBACK": {
        if (a.length !== 0) break;
        if (snaps.length === 0) {
          res = [3n, 0n];
          break;
        }
        store = snaps.pop() as Map<string, Entry>;
        res = [0n, BigInt(snaps.length)];
        break;
      }
      default:
        break;
    }
    if (res === null) res = [4n, 0n];
    out.push(res[0], res[1]);
  }
  out.push(liveCount(), BigInt(snaps.length));
  return out;
}
