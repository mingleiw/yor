export function elevator(floors: bigint, cap: bigint, reqs: bigint[]): bigint[] {
  if (reqs.length % 4 !== 0) return [-1n];
  const F = Number(floors), C = Number(cap);
  const m = reqs.length / 4;
  const T: number[] = [], FR: number[] = [], TO: number[] = [], PA: number[] = [];
  const valid: boolean[] = [];
  const state: number[] = []; // 0 not arrived, 1 waiting, 2 in car, 3 delivered, 4 gave up
  const pick: number[] = [], drop: number[] = [];
  let remaining = 0;
  for (let i = 0; i < m; i++) {
    const t = Number(reqs[4 * i]), f = Number(reqs[4 * i + 1]), to = Number(reqs[4 * i + 2]), pa = Number(reqs[4 * i + 3]);
    T.push(t); FR.push(f); TO.push(to); PA.push(pa);
    const ok = t >= 0 && t <= 200 && f >= 0 && f < F && to >= 0 && to < F && f !== to && pa >= 0;
    valid.push(ok);
    state.push(0); pick.push(-1); drop.push(-1);
    if (ok) remaining++;
  }
  let lines: number[][] = [];
  for (let f = 0; f < F; f++) lines.push([]);
  let car: number[] = [];
  let p = 0, dir = 0, moves = 0, stops = 0;
  for (let t = 0; remaining > 0 && t < 10000000; t++) {
    // 1. give up
    for (let f = 0; f < F; f++) {
      lines[f] = lines[f].filter((i) => {
        if (t > T[i] + PA[i]) { state[i] = 4; remaining--; return false; }
        return true;
      });
    }
    // 2. arrive
    for (let i = 0; i < m; i++) {
      if (valid[i] && T[i] === t) { lines[FR[i]].push(i); state[i] = 1; }
    }
    // 3. direction
    const room = car.filter((i) => TO[i] !== p).length < C;
    let waitAbove = false, waitBelow = false;
    for (let f = 0; f < F; f++) {
      if (lines[f].length > 0) { if (f > p) waitAbove = true; if (f < p) waitBelow = true; }
    }
    const targetUp = car.some((i) => TO[i] > p) || waitAbove;
    const targetDown = car.some((i) => TO[i] < p) || waitBelow;
    const hereUp = room && lines[p].some((i) => TO[i] > p);
    const hereDown = room && lines[p].some((i) => TO[i] < p);
    if (dir === 1) {
      dir = (targetUp || hereUp) ? 1 : (targetDown || hereDown) ? -1 : 0;
    } else if (dir === -1) {
      dir = (targetDown || hereDown) ? -1 : (targetUp || hereUp) ? 1 : 0;
    } else {
      if (lines[p].length > 0) dir = TO[lines[p][0]] > p ? 1 : -1;
      else {
        for (let d = 1; d < F; d++) {
          if (p - d >= 0 && lines[p - d].length > 0) { dir = -1; break; }
          if (p + d < F && lines[p + d].length > 0) { dir = 1; break; }
        }
      }
    }
    // 4. act
    const wants = (i: number) => dir === 1 ? TO[i] > p : dir === -1 ? TO[i] < p : false;
    const stop = car.some((i) => TO[i] === p) || (room && lines[p].some(wants));
    if (stop) {
      stops++;
      car = car.filter((i) => {
        if (TO[i] === p) { drop[i] = t; state[i] = 3; remaining--; return false; }
        return true;
      });
      const rest: number[] = [];
      for (const i of lines[p]) {
        if (wants(i) && car.length < C) { car.push(i); pick[i] = t; state[i] = 2; }
        else rest.push(i);
      }
      lines[p] = rest;
    } else if (dir !== 0) {
      p += dir; moves++;
    }
  }
  const out: bigint[] = [BigInt(moves), BigInt(stops)];
  for (let i = 0; i < m; i++) {
    if (!valid[i]) out.push(-2n, -2n);
    else if (state[i] === 4) out.push(-3n, -3n);
    else out.push(BigInt(pick[i]), BigInt(drop[i]));
  }
  return out;
}
