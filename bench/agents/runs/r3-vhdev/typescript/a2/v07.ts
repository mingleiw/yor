interface Acct {
  open: boolean;
  bal: bigint;
  wn: bigint;
  wt: bigint;
  frozen: boolean;
}

export function ledger(ops: bigint[]): bigint[] {
  const argc: Record<string, number> = { "1": 1, "2": 2, "3": 2, "4": 3, "5": 1, "6": 0 };
  const cmds: bigint[][] = [];
  let p = 0;
  while (p < ops.length) {
    const op = ops[p];
    const key = op.toString();
    if (!Object.prototype.hasOwnProperty.call(argc, key)) return [-1n];
    const c = argc[key];
    if (p + 1 + c > ops.length) return [-1n];
    cmds.push(ops.slice(p, p + 1 + c));
    p += 1 + c;
  }
  const accts: Acct[] = [];
  for (let k = 0; k <= 9; k++) accts.push({ open: false, bal: 0n, wn: 0n, wt: 0n, frozen: false });
  const inRange = (a: bigint): boolean => a >= 1n && a <= 9n;
  const res: bigint[] = [];
  for (const cmd of cmds) {
    const op = cmd[0];
    let code = 0n;
    if (op === 1n) {
      const a = cmd[1];
      if (!inRange(a)) code = 1n;
      else if (accts[Number(a)].open) code = 2n;
      else {
        const ac = accts[Number(a)];
        ac.open = true; ac.bal = 0n; ac.wn = 0n; ac.wt = 0n; ac.frozen = false;
      }
    } else if (op === 2n) {
      const a = cmd[1], x = cmd[2];
      if (!inRange(a)) code = 1n;
      else if (!accts[Number(a)].open) code = 3n;
      else if (x <= 0n) code = 4n;
      else accts[Number(a)].bal += x;
    } else if (op === 3n) {
      const a = cmd[1], x = cmd[2];
      if (!inRange(a)) code = 1n;
      else {
        const ac = accts[Number(a)];
        const fee = ac.wn >= 3n ? 2n : 0n;
        if (!ac.open) code = 3n;
        else if (x <= 0n) code = 4n;
        else if (ac.frozen) code = 5n;
        else if (ac.wt + x > 500n) code = 6n;
        else if (ac.bal - x - fee < -100n) code = 7n;
        else {
          ac.bal -= x + fee;
          ac.wn += 1n;
          ac.wt += x;
        }
      }
    } else if (op === 4n) {
      const a = cmd[1], b = cmd[2], x = cmd[3];
      if (!inRange(a) || !inRange(b)) code = 1n;
      else if (a === b) code = 8n;
      else {
        const A = accts[Number(a)], B = accts[Number(b)];
        if (!A.open || !B.open) code = 3n;
        else if (x <= 0n) code = 4n;
        else if (A.frozen) code = 5n;
        else if (A.bal - x < 0n) code = 7n;
        else {
          A.bal -= x;
          B.bal += x;
        }
      }
    } else if (op === 5n) {
      const a = cmd[1];
      if (!inRange(a)) code = 1n;
      else {
        const ac = accts[Number(a)];
        if (!ac.open) code = 3n;
        else if (ac.bal !== 0n) code = 9n;
        else ac.open = false;
      }
    } else {
      for (let k = 1; k <= 9; k++) {
        const ac = accts[k];
        if (!ac.open) continue;
        if (ac.bal < 0n) {
          ac.bal -= (-ac.bal + 9n) / 10n;
        } else if (ac.bal >= 1000n) {
          ac.bal += ac.bal / 1000n;
        }
        if (ac.bal < -100n) ac.frozen = true;
        else if (ac.bal >= 0n) ac.frozen = false;
        ac.wn = 0n;
        ac.wt = 0n;
      }
    }
    res.push(code);
  }
  for (let k = 1; k <= 9; k++) res.push(accts[k].open ? accts[k].bal : 0n);
  return res;
}
