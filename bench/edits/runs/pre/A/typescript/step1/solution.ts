export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  const n = BigInt(balances.length);
  if (balances.some((b) => b < 0n)) throw new Error("negative balance");
  if (src < 0n || src >= n || dst < 0n || dst >= n || src === dst) throw new Error("bad account");
  if (amount < 1n || amount > balances[Number(src)]) throw new Error("bad amount");
  const out = balances.slice();
  out[Number(src)] -= amount;
  out[Number(dst)] += amount;
  return out;
}

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  const b = balances.slice();
  const n = BigInt(b.length);
  for (let g = 0; g + 2 < ops.length; g += 3) {
    const s = ops[g], d = ops[g + 1], a = ops[g + 2];
    if (s >= 0n && s < n && d >= 0n && d < n && s !== d && a >= 1n && a <= b[Number(s)]) {
      b[Number(s)] -= a;
      b[Number(d)] += a;
    }
  }
  return b;
}

export function richest(balances: bigint[]): bigint {
  let best = 0;
  for (let i = 1; i < balances.length; i++) if (balances[i] >= balances[best]) best = i; // ties: largest index
  return BigInt(best);
}

export function total(balances: bigint[]): bigint {
  let sum = 0n;
  for (const b of balances) sum += b;
  return sum;
}
