export function lfu(cap: bigint, ops: bigint[]): bigint[] {
  interface Entry { value: bigint; count: bigint; last: number }
  const cache = new Map<bigint, Entry>();
  const out: bigint[] = [];
  let tick = 0;
  for (let i = 0; i + 2 < ops.length; i += 3) {
    const op = ops[i], key = ops[i + 1], value = ops[i + 2];
    if (op === 1n) {
      const e = cache.get(key);
      if (e === undefined) { out.push(-1n); }
      else { out.push(e.value); e.count += 1n; e.last = ++tick; }
    } else if (op === 2n) {
      const e = cache.get(key);
      if (e !== undefined) { e.value = value; e.count += 1n; e.last = ++tick; }
      else {
        if (cap <= 0n) continue;
        if (BigInt(cache.size) >= cap) {
          let victim: bigint | null = null;
          let ve: Entry | null = null;
          for (const [k, v] of cache) {
            if (ve === null || v.count < ve.count || (v.count === ve.count && v.last < ve.last)) {
              victim = k; ve = v;
            }
          }
          if (victim !== null) cache.delete(victim);
        }
        cache.set(key, { value, count: 1n, last: ++tick });
      }
    }
  }
  return out;
}
