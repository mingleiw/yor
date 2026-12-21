export function lru(cap: bigint, ops: bigint[]): bigint[] {
  const m = new Map<bigint, bigint>();
  const out: bigint[] = [];
  for (let i = 0; i + 2 < ops.length; i += 3) {
    const op = ops[i], key = ops[i + 1], value = ops[i + 2];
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
      if (cap <= 0n) continue;
      m.delete(key);
      m.set(key, value);
      while (BigInt(m.size) > cap) {
        const first = m.keys().next().value as bigint;
        m.delete(first);
      }
    }
  }
  return out;
}
