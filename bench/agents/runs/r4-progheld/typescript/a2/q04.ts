type Proc = {
  bursts: number[];
  idx: number; // index of current burst
  rem: number; // remaining of current CPU burst
  level: number;
  readyAt: number; // tick at which it becomes ready (-1 if not pending)
  wait: number;
  finish: number;
  done: boolean;
};

export function cpu_sched(procs: bigint[]): bigint[] {
  const vals = procs.map((x) => Number(x));
  const ps: Proc[] = [];
  let i = 0;
  while (i < vals.length) {
    const k = BigInt(ps.length);
    const arr = vals[i];
    if (arr < 0 || arr > 100) return [-1n, k];
    if (i + 1 >= vals.length) return [-1n, k];
    const n = vals[i + 1];
    if (n < 1 || n > 9 || n % 2 === 0) return [-1n, k];
    const bursts: number[] = [];
    for (let j = 0; j < n; j++) {
      const p = i + 2 + j;
      if (p >= vals.length) return [-1n, k];
      const b = vals[p];
      if (b < 1 || b > 20) return [-1n, k];
      bursts.push(b);
    }
    ps.push({ bursts, idx: 0, rem: bursts[0], level: 0, readyAt: arr, wait: 0, finish: 0, done: false });
    i += 2 + n;
  }

  const quantum = [2, 4];
  const queues: number[][] = [[], [], []];
  let running = -1;
  let qUse = 0;
  let dispatches = 0;
  let remaining = ps.length;

  for (let t = 0; remaining > 0; t++) {
    // 1. arrivals / I/O completions
    for (let p = 0; p < ps.length; p++) {
      if (!ps[p].done && ps[p].readyAt === t) {
        ps[p].readyAt = -1;
        queues[ps[p].level].push(p);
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
          qUse = 0;
          dispatches++;
          break;
        }
      }
    }
    // 4. run
    if (running >= 0) {
      ps[running].rem--;
      qUse++;
    }
    for (let q = 0; q < 3; q++) for (const p of queues[q]) ps[p].wait++;
    // 5. end of tick
    if (running >= 0) {
      const pr = ps[running];
      if (pr.rem === 0) {
        if (pr.idx === pr.bursts.length - 1) {
          pr.done = true;
          pr.finish = t + 1;
          remaining--;
        } else {
          const L = pr.bursts[pr.idx + 1];
          pr.readyAt = t + 1 + L;
          pr.idx += 2;
          pr.rem = pr.bursts[pr.idx];
        }
        running = -1;
      } else if (pr.level < 2 && qUse === quantum[pr.level]) {
        pr.level++;
        queues[pr.level].push(running);
        running = -1;
      }
    }
  }

  const out: bigint[] = [BigInt(dispatches)];
  for (const p of ps) out.push(BigInt(p.finish), BigInt(p.wait), BigInt(p.level));
  return out;
}
