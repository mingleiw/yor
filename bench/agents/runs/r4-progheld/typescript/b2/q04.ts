type Proc = {
  arrival: number;
  bursts: number[];
  idx: number; // index of current burst
  rem: number;
  level: number;
  wait: number;
  finish: number;
  readyAt: number; // -1 when not pending
  done: boolean;
};

export function cpu_sched(procs: bigint[]): bigint[] {
  const ps: Proc[] = [];
  let i = 0;
  const len = procs.length;
  while (i < len) {
    const k = BigInt(ps.length);
    const a = procs[i];
    if (a < 0n || a > 100n) return [-1n, k];
    if (i + 1 >= len) return [-1n, k];
    const n = procs[i + 1];
    if (n < 1n || n > 9n || n % 2n === 0n) return [-1n, k];
    const nn = Number(n);
    const bursts: number[] = [];
    for (let j = 0; j < nn; j++) {
      const p = i + 2 + j;
      if (p >= len) return [-1n, k];
      const b = procs[p];
      if (b < 1n || b > 20n) return [-1n, k];
      bursts.push(Number(b));
    }
    ps.push({
      arrival: Number(a), bursts, idx: 0, rem: bursts[0], level: 0,
      wait: 0, finish: -1, readyAt: Number(a), done: false,
    });
    i += 2 + nn;
  }

  const QUANT = [2, 4];
  const queues: number[][] = [[], [], []];
  let running = -1;
  let quantUse = 0;
  let dispatches = 0;
  let finished = 0;
  for (let t = 0; finished < ps.length; t++) {
    // 1. arrivals / I/O completions
    for (let p = 0; p < ps.length; p++) {
      const pr = ps[p];
      if (!pr.done && pr.readyAt === t) {
        pr.readyAt = -1;
        queues[pr.level].push(p);
      }
    }
    // 2. preemption
    if (running >= 0) {
      const lv = ps[running].level;
      let pre = false;
      for (let q = 0; q < lv; q++) if (queues[q].length > 0) pre = true;
      if (pre) {
        queues[lv].push(running);
        running = -1;
      }
    }
    // 3. dispatch
    if (running < 0) {
      for (let q = 0; q < 3; q++) {
        if (queues[q].length > 0) {
          running = queues[q].shift() as number;
          quantUse = 0;
          dispatches++;
          break;
        }
      }
    }
    // 4. run + waiting
    if (running >= 0) {
      ps[running].rem--;
      quantUse++;
    }
    for (let q = 0; q < 3; q++) for (const p of queues[q]) ps[p].wait++;
    // 5. end of tick
    if (running >= 0) {
      const pr = ps[running];
      if (pr.rem === 0) {
        if (pr.idx === pr.bursts.length - 1) {
          pr.done = true;
          pr.finish = t + 1;
          finished++;
        } else {
          const L = pr.bursts[pr.idx + 1];
          pr.readyAt = t + 1 + L;
          pr.idx += 2;
          pr.rem = pr.bursts[pr.idx];
        }
        running = -1;
      } else if (pr.level < 2 && quantUse === QUANT[pr.level]) {
        pr.level++;
        queues[pr.level].push(running);
        running = -1;
      }
    }
  }

  const out: bigint[] = [BigInt(dispatches)];
  for (const pr of ps) out.push(BigInt(pr.finish), BigInt(pr.wait), BigInt(pr.level));
  return out;
}
