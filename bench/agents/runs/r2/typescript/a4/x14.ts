export function lru(cap: bigint, ops: bigint[]): bigint[] {
  const out: bigint[] = [];
  const cache = new Map<bigint, bigint>(); // insertion order = recency (oldest first)
  for (let i = 0; i + 2 < ops.length; i += 3) {
    const op = ops[i];
    const key = ops[i + 1];
    const value = ops[i + 2];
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
      if (cap <= 0n) continue;
      if (cache.has(key)) cache.delete(key);
      cache.set(key, value);
      while (BigInt(cache.size) > cap) {
        const oldest = cache.keys().next().value as bigint;
        cache.delete(oldest);
      }
    }
  }
  return out;
}
