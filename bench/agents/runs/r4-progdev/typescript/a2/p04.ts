export function elevator(floors: bigint, cap: bigint, reqs: bigint[]): bigint[] {
  if (reqs.length % 4 !== 0) return [-1n];
  const F = Number(floors);
  const C = Number(cap);
  const m = reqs.length / 4;
  const time: number[] = [], from: number[] = [], to: number[] = [], pat: number[] = [];
  const valid: boolean[] = [];
  const pick: number[] = [], drop: number[] = [];
  let remaining = 0;
  for (let i = 0; i < m; i++) {
    const tm = reqs[4 * i], fr = reqs[4 * i + 1], tt = reqs[4 * i + 2], pa = reqs[4 * i + 3];
    const ok =
      tm >= 0n && tm <= 200n &&
      fr >= 0n && fr < floors &&
      tt >= 0n && tt < floors &&
      fr !== tt && pa >= 0n;
    valid.push(ok);
    time.push(Number(tm)); from.push(Number(fr)); to.push(Number(tt)); pat.push(Number(pa));
    if (ok) { remaining++; pick.push(-1); drop.push(-1); }
    else { pick.push(-2); drop.push(-2); }
  }
  const wants = (id: number): number => (to[id] > from[id] ? 1 : -1);
  let lines: number[][] = [];
  for (let f = 0; f < F; f++) lines.push([]);
  let car: number[] = [];
  let dir = 0; // 0 IDLE, 1 UP, -1 DOWN
  let p = 0;
  let moves = 0, stops = 0;
  for (let t = 0; remaining > 0 && t < 10000000; t++) {
    // 1. give up
    for (let f = 0; f < F; f++) {
      lines[f] = lines[f].filter((id) => {
        if (t > time[id] + pat[id]) {
          pick[id] = -3; drop[id] = -3; remaining--;
          return false;
        }
        return true;
      });
    }
    // 2. arrive
    for (let i = 0; i < m; i++) {
      if (valid[i] && time[i] === t) lines[from[i]].push(i);
    }
    // 3. choose direction
    const notHere = car.filter((id) => to[id] !== p).length;
    const room = notHere < C;
    let waitAbove = false, waitBelow = false;
    for (let f = 0; f < F; f++) {
      if (lines[f].length > 0) {
        if (f > p) waitAbove = true;
        if (f < p) waitBelow = true;
      }
    }
    const targetUp = car.some((id) => to[id] > p) || waitAbove;
    const targetDown = car.some((id) => to[id] < p) || waitBelow;
    const hereUp = room && lines[p].some((id) => wants(id) === 1);
    const hereDown = room && lines[p].some((id) => wants(id) === -1);
    if (dir === 1) {
      dir = targetUp || hereUp ? 1 : targetDown || hereDown ? -1 : 0;
    } else if (dir === -1) {
      dir = targetDown || hereDown ? -1 : targetUp || hereUp ? 1 : 0;
    } else {
      if (lines[p].length > 0) dir = wants(lines[p][0]);
      else {
        let nd = 0;
        for (let d = 1; d < F && nd === 0; d++) {
          if (p - d >= 0 && lines[p - d].length > 0) nd = -1;
          else if (p + d < F && lines[p + d].length > 0) nd = 1;
        }
        dir = nd;
      }
    }
    // 4. act
    const dropHere = car.some((id) => to[id] === p);
    const board = room && dir !== 0 && lines[p].some((id) => wants(id) === dir);
    if (dropHere || board) {
      stops++;
      car = car.filter((id) => {
        if (to[id] === p) { drop[id] = t; remaining--; return false; }
        return true;
      });
      if (dir !== 0) {
        const rest: number[] = [];
        for (const id of lines[p]) {
          if (wants(id) === dir && car.length < C) { car.push(id); pick[id] = t; }
          else rest.push(id);
        }
        lines[p] = rest;
      }
    } else if (dir !== 0) {
      p += dir;
      moves++;
    }
  }
  const out: bigint[] = [BigInt(moves), BigInt(stops)];
  for (let i = 0; i < m; i++) { out.push(BigInt(pick[i])); out.push(BigInt(drop[i])); }
  return out;
}
