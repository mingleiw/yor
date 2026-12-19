type Blk = { s: number; l: number; free: boolean };

export function heap_sim(size: bigint, ops: bigint[]): bigint[] {
  // Phase 1: split into commands.
  const cmds: number[][] = [];
  let i = 0;
  while (i < ops.length) {
    const op = ops[i];
    const ar = op === 1n || op === 2n ? 1 : op === 3n || op === 4n ? 2 : -1;
    if (ar < 0) return [-1n, BigInt(cmds.length)];
    if (i + ar >= ops.length) return [-1n, BigInt(cmds.length)];
    const c: number[] = [Number(op)];
    for (let k = 1; k <= ar; k++) c.push(Number(ops[i + k]));
    cmds.push(c);
    i += ar + 1;
  }

  const blocks: Blk[] = [{ s: 0, l: Number(size), free: true }];
  const res: bigint[] = [];
  const roundUp = (n: number): number => Math.ceil(n / 4) * 4;

  // Best fit; al = 0 means plain ALLOC. Returns [index, address] or null.
  const findBest = (m: number, al: number): [number, number] | null => {
    let best = -1;
    let bestS = -1;
    for (let k = 0; k < blocks.length; k++) {
      const b = blocks[k];
      if (!b.free) continue;
      const s0 = al > 0 ? Math.ceil(b.s / al) * al : b.s;
      if (s0 + m > b.s + b.l) continue;
      if (best < 0 || b.l < blocks[best].l) {
        best = k;
        bestS = s0;
      }
    }
    return best < 0 ? null : [best, bestS];
  };

  const place = (idx: number, s0: number, m: number): void => {
    const b = blocks[idx];
    const end = b.s + b.l;
    const parts: Blk[] = [];
    if (s0 > b.s) parts.push({ s: b.s, l: s0 - b.s, free: true });
    parts.push({ s: s0, l: m, free: false });
    if (end > s0 + m) parts.push({ s: s0 + m, l: end - (s0 + m), free: true });
    blocks.splice(idx, 1, ...parts);
  };

  // Mark block idx free and merge with neighbours.
  const freeAt = (idx: number): void => {
    blocks[idx].free = true;
    if (idx + 1 < blocks.length && blocks[idx + 1].free) {
      blocks[idx].l += blocks[idx + 1].l;
      blocks.splice(idx + 1, 1);
    }
    if (idx - 1 >= 0 && blocks[idx - 1].free) {
      blocks[idx - 1].l += blocks[idx].l;
      blocks.splice(idx, 1);
    }
  };

  const findAlloc = (a: number): number => {
    for (let k = 0; k < blocks.length; k++) if (!blocks[k].free && blocks[k].s === a) return k;
    return -1;
  };

  for (const c of cmds) {
    const op = c[0];
    if (op === 1) {
      const n = c[1];
      if (n < 1) { res.push(-3n); continue; }
      const m = roundUp(n);
      const f = findBest(m, 0);
      if (!f) { res.push(-1n); continue; }
      place(f[0], f[1], m);
      res.push(BigInt(f[1]));
    } else if (op === 4) {
      const al = c[1];
      const n = c[2];
      if (![4, 8, 16, 32, 64].includes(al) || n < 1) { res.push(-3n); continue; }
      const m = roundUp(n);
      const f = findBest(m, al);
      if (!f) { res.push(-1n); continue; }
      place(f[0], f[1], m);
      res.push(BigInt(f[1]));
    } else if (op === 2) {
      const idx = findAlloc(c[1]);
      if (idx < 0) { res.push(-2n); continue; }
      freeAt(idx);
      res.push(0n);
    } else {
      const a = c[1];
      const n = c[2];
      const idx = findAlloc(a);
      if (idx < 0) { res.push(-2n); continue; }
      if (n < 1) { res.push(-3n); continue; }
      const m = roundUp(n);
      const b = blocks[idx];
      const cl = b.l;
      if (m === cl) { res.push(BigInt(a)); continue; }
      if (m < cl) {
        b.l = m;
        blocks.splice(idx + 1, 0, { s: a + m, l: cl - m, free: false });
        freeAt(idx + 1);
        res.push(BigInt(a));
        continue;
      }
      const nx = idx + 1 < blocks.length ? blocks[idx + 1] : null;
      if (nx && nx.free && cl + nx.l >= m) {
        const d = m - cl;
        b.l = m;
        nx.s += d;
        nx.l -= d;
        if (nx.l === 0) blocks.splice(idx + 1, 1);
        res.push(BigInt(a));
        continue;
      }
      const f = findBest(m, 0);
      if (!f) { res.push(-1n); continue; }
      place(f[0], f[1], m);
      freeAt(findAlloc(a));
      res.push(BigInt(f[1]));
    }
  }

  const frees = blocks.filter((b) => b.free);
  res.push(BigInt(frees.length));
  for (const b of frees) { res.push(BigInt(b.s)); res.push(BigInt(b.l)); }
  let used = 0;
  for (const b of blocks) if (!b.free) used += b.l;
  res.push(BigInt(used));
  return res;
}
