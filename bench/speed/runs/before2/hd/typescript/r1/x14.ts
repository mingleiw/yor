export function lru(cap: bigint, ops: bigint[]): bigint[] {
  const c = Number(cap);
  const m = new Map<bigint, bigint>();
  const out: bigint[] = [];
  for (let i = 0; i + 2 < ops.length; i += 3) {
    const op = ops[i];
    const key = ops[i + 1];
    const value = ops[i + 2];
    if (op === 1n) {
      const v = m.get(key);
      if (v === undefined) {
        out.push(-1n);
      } else {
        m.delete(key);
        m.set(key, v);
        out.push(v);
      }
    } else if (op === 2n) {
      if (m.has(key)) m.delete(key);
      m.set(key, value);
      while (m.size > c) {
        const first = m.keys().next();
        if (first.done) break;
        m.delete(first.value);
      }
    }
  }
  return out;
}
