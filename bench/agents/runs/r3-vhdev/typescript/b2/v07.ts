interface Acct {
  open: boolean;
  bal: bigint;
  wn: bigint;
  wt: bigint;
  frozen: boolean;
}

export function ledger(ops: bigint[]): bigint[] {
  const argc: { [k: string]: number } = { "1": 1, "2": 2, "3": 2, "4": 3, "5": 1, "6": 0 };
  const cmds: bigint[][] = [];
  let i = 0;
  while (i < ops.length) {
    const op = ops[i];
    const key = op.toString();
    if (!(key in argc)) return [-1n];
    const k = argc[key];
    if (i + 1 + k > ops.length) return [-1n];
    cmds.push(ops.slice(i, i + 1 + k));
    i += 1 + k;
  }
  const acc: Acct[] = [];
  for (let j = 0; j <= 9; j++) acc.push({ open: false, bal: 0n, wn: 0n, wt: 0n, frozen: false });
  const inRange = (a: bigint): boolean => a >= 1n && a <= 9n;
  const res: bigint[] = [];
  for (const c of cmds) {
    const op = c[0];
    let code = 0n;
    if (op === 1n) {
      const a = c[1];
      if (!inRange(a)) code = 1n;
      else if (acc[Number(a)].open) code = 2n;
      else acc[Number(a)] = { open: true, bal: 0n, wn: 0n, wt: 0n, frozen: false };
    } else if (op === 2n) {
      const a = c[1], x = c[2];
      if (!inRange(a)) code = 1n;
      else if (!acc[Number(a)].open) code = 3n;
      else if (x <= 0n) code = 4n;
      else acc[Number(a)].bal += x;
    } else if (op === 3n) {
      const a = c[1], x = c[2];
      if (!inRange(a)) code = 1n;
      else {
        const A = acc[Number(a)];
        const fee = A.wn >= 3n ? 2n : 0n;
        if (!A.open) code = 3n;
        else if (x <= 0n) code = 4n;
        else if (A.frozen) code = 5n;
        else if (A.wt + x > 500n) code = 6n;
        else if (A.bal - x - fee < -100n) code = 7n;
        else {
          A.bal -= x + fee;
          A.wn += 1n;
          A.wt += x;
        }
      }
    } else if (op === 4n) {
      const a = c[1], b = c[2], x = c[3];
      if (!inRange(a) || !inRange(b)) code = 1n;
      else if (a === b) code = 8n;
      else {
        const A = acc[Number(a)], B = acc[Number(b)];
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
      const a = c[1];
      if (!inRange(a)) code = 1n;
      else if (!acc[Number(a)].open) code = 3n;
      else if (acc[Number(a)].bal !== 0n) code = 9n;
      else acc[Number(a)].open = false;
    } else {
      for (let j = 1; j <= 9; j++) {
        const A = acc[j];
        if (!A.open) continue;
        if (A.bal < 0n) {
          const nb = -A.bal;
          A.bal -= (nb + 9n) / 10n;
        } else if (A.bal >= 1000n) {
          A.bal += A.bal / 1000n;
        }
        if (A.bal < -100n) A.frozen = true;
        else if (A.bal >= 0n) A.frozen = false;
        A.wn = 0n;
        A.wt = 0n;
      }
    }
    res.push(code);
  }
  for (let j = 1; j <= 9; j++) res.push(acc[j].open ? acc[j].bal : 0n);
  return res;
}
