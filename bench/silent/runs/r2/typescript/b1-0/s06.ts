export function ledger(n: bigint, cap: bigint, ops: bigint[]): bigint[] {
  const cnt = Number(n);
  const bal: bigint[] = [];
  const frozen: boolean[] = [];
  for (let i = 0; i < cnt; i++) {
    bal.push(0n);
    frozen.push(false);
  }
  let rejected = 0n;
  for (let i = 0; i + 2 < ops.length; i += 3) {
    const op = ops[i];
    const x = Number(ops[i + 1]);
    const y = ops[i + 2];
    if (op === 1n) {
      if (frozen[x] || bal[x] + y > cap) { rejected++; continue; }
      bal[x] += y;
    } else if (op === 2n) {
      if (frozen[x] || bal[x] < y) { rejected++; continue; }
      bal[x] -= y;
    } else if (op === 3n) {
      const yi = Number(y);
      if (x === yi || frozen[x] || frozen[yi]) { rejected++; continue; }
      const amt = bal[x] / 2n; // balances are never negative, so truncation == floor
      const amtF = bal[x] >= 0n ? amt : (bal[x] % 2n === 0n ? amt : amt - 1n);
      if (amtF === 0n || bal[yi] + amtF > cap) { rejected++; continue; }
      bal[x] -= amtF;
      bal[yi] += amtF;
    } else if (op === 4n) {
      if (frozen[x]) { rejected++; continue; }
      frozen[x] = true;
    } else {
      rejected++;
    }
  }
  const res = bal.slice();
  res.push(rejected);
  return res;
}
