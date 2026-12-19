export function lru(cap: bigint, ops: bigint[]): bigint[] {
  const cache = new Map<bigint, bigint>();
  const out: bigint[] = [];
  for (let i = 0; i + 2 < ops.length; i += 3) {
    const op = ops[i], key = ops[i + 1], value = ops[i + 2];
    if (op === 1n) {
      if (cache.has(key)) {
        const v = cache.get(key) as bigint;
        cache.delete(key);
        cache.set(key, v);
        out.push(v);
      } else {
        out.push(-1n);
      }
    } else if (op === 2n) {
      if (cache.has(key)) cache.delete(key);
      cache.set(key, value);
      while (BigInt(cache.size) > cap) {
        const first = cache.keys().next();
        if (first.done) break;
        cache.delete(first.value);
      }
    }
  }
  return out;
}
