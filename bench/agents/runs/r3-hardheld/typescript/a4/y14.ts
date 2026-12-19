export function lfu(cap: bigint, ops: bigint[]): bigint[] {
  const store = new Map<bigint, { value: bigint; count: bigint; last: number }>();
  const out: bigint[] = [];
  let clock = 0;
  for (let i = 0; i + 2 < ops.length; i += 3) {
    const op = ops[i];
    const key = ops[i + 1];
    const value = ops[i + 2];
    if (op === 1n) {
      const e = store.get(key);
      if (e === undefined) {
        out.push(-1n);
      } else {
        out.push(e.value);
        e.count += 1n;
        e.last = ++clock;
      }
    } else if (op === 2n) {
      const e = store.get(key);
      if (e !== undefined) {
        e.value = value;
        e.count += 1n;
        e.last = ++clock;
      } else {
        if (cap <= 0n) continue;
        if (BigInt(store.size) >= cap) {
          let victim: bigint | null = null;
          let vc = 0n;
          let vl = 0;
          for (const [k, v] of store) {
            if (victim === null || v.count < vc || (v.count === vc && v.last < vl)) {
              victim = k;
              vc = v.count;
              vl = v.last;
            }
          }
          if (victim !== null) store.delete(victim);
        }
        store.set(key, { value, count: 1n, last: ++clock });
      }
    }
  }
  return out;
}
