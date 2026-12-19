type Blk = { s: number; l: number; a: boolean };

function arityOf(op: number): number {
  switch (op) {
    case 1: return 1;
    case 2: return 1;
    case 3: return 2;
    case 4: return 2;
    default: return -1;
  }
}

export function heap_sim(size: bigint, ops: bigint[]): bigint[] {
  const o = ops.map((x) => Number(x));
  const cmds: number[][] = [];
  let i = 0;
  while (i < o.length) {
    const ar = arityOf(o[i]);
    if (ar < 0) return [-1n, BigInt(cmds.length)];
    if (i + ar >= o.length) return [-1n, BigInt(cmds.length)];
    cmds.push(o.slice(i, i + ar + 1));
    i += ar + 1;
  }

  let blocks: Blk[] = [{ s: 0, l: Number(size), a: false }];

  const normalize = (): void => {
    const out: Blk[] = [];
    for (const b of blocks) {
      if (b.l <= 0) continue;
      const last = out.length > 0 ? out[out.length - 1] : undefined;
      if (last !== undefined && !last.a && !b.a) {
        last.l += b.l;
      } else {
        out.push({ s: b.s, l: b.l, a: b.a });
      }
    }
    blocks = out;
  };

  const roundUp = (n: number): number => Math.ceil(n / 4) * 4;

  // best fit for plain alloc; returns block index or -1
  const findFit = (m: number): number => {
    let best = -1;
    for (let j = 0; j < blocks.length; j++) {
      const b = blocks[j];
      if (b.a || b.l < m) continue;
      if (best < 0 || b.l < blocks[best].l) best = j;
    }
    return best;
  };

  // place allocated [ns, ns+m) inside free block j
  const place = (j: number, ns: number, m: number): void => {
    const b = blocks[j];
    const end = b.s + b.l;
    const repl: Blk[] = [
      { s: b.s, l: ns - b.s, a: false },
      { s: ns, l: m, a: true },
      { s: ns + m, l: end - (ns + m), a: false },
    ];
    blocks.splice(j, 1, ...repl);
    normalize();
  };

  const findAlloc = (a: number): number => {
    for (let j = 0; j < blocks.length; j++) {
      if (blocks[j].a && blocks[j].s === a) return j;
    }
    return -1;
  };

  const results: number[] = [];
  for (const c of cmds) {
    const op = c[0];
    if (op === 1) {
      const n = c[1];
      if (n < 1) { results.push(-3); continue; }
      const m = roundUp(n);
      const j = findFit(m);
      if (j < 0) { results.push(-1); continue; }
      const ns = blocks[j].s;
      place(j, ns, m);
      results.push(ns);
    } else if (op === 4) {
      const al = c[1];
      const n = c[2];
      if (![4, 8, 16, 32, 64].includes(al) || n < 1) { results.push(-3); continue; }
      const m = roundUp(n);
      let best = -1;
      let bestS = 0;
      for (let j = 0; j < blocks.length; j++) {
        const b = blocks[j];
        if (b.a) continue;
        const s2 = Math.ceil(b.s / al) * al;
        if (s2 + m > b.s + b.l) continue;
        if (best < 0 || b.l < blocks[best].l) { best = j; bestS = s2; }
      }
      if (best < 0) { results.push(-1); continue; }
      place(best, bestS, m);
      results.push(bestS);
    } else if (op === 2) {
      const a = c[1];
      const k = findAlloc(a);
      if (k < 0) { results.push(-2); continue; }
      blocks[k].a = false;
      normalize();
      results.push(0);
    } else {
      // op === 3
      const a = c[1];
      const n = c[2];
      const k = findAlloc(a);
      if (k < 0) { results.push(-2); continue; }
      if (n < 1) { results.push(-3); continue; }
      const m = roundUp(n);
      const cl = blocks[k].l;
      if (m === cl) { results.push(a); continue; }
      if (m < cl) {
        blocks[k].l = m;
        blocks.splice(k + 1, 0, { s: a + m, l: cl - m, a: false });
        normalize();
        results.push(a);
        continue;
      }
      const nx = k + 1 < blocks.length ? blocks[k + 1] : undefined;
      if (nx !== undefined && !nx.a && cl + nx.l >= m) {
        blocks[k].l = m;
        nx.s += m - cl;
        nx.l -= m - cl;
        normalize();
        results.push(a);
        continue;
      }
      const j = findFit(m);
      if (j < 0) { results.push(-1); continue; }
      const ns = blocks[j].s;
      place(j, ns, m);
      const k2 = findAlloc(a);
      blocks[k2].a = false;
      normalize();
      results.push(ns);
    }
  }

  const out: bigint[] = results.map((x) => BigInt(x));
  const free = blocks.filter((b) => !b.a);
  out.push(BigInt(free.length));
  for (const b of free) { out.push(BigInt(b.s)); out.push(BigInt(b.l)); }
  let used = 0;
  for (const b of blocks) if (b.a) used += b.l;
  out.push(BigInt(used));
  return out;
}
