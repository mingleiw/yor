
function inRange(balances: bigint[], i: bigint): boolean {
  return i >= 0n && i < BigInt(balances.length);
}

export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  if (!inRange(balances, src)) throw new RangeError(`transfer: src ${src} out of range`);
  if (!inRange(balances, dst)) throw new RangeError(`transfer: dst ${dst} out of range`);
  if (src === dst) throw new Error("transfer: src and dst must differ");
  if (amount < 1n) throw new RangeError(`transfer: amount ${amount} must be >= 1`);
  for (const b of balances) {
    if (b < 0n) throw new RangeError("transfer: negative balance in input");
  }
  const s = Number(src);
  const d = Number(dst);
  if (amount > balances[s]) throw new RangeError("transfer: amount exceeds source balance");
  const result = balances.slice();
  result[s] -= amount;
  result[d] += amount;
  return result;
}

// Copies once and applies valid groups in place on the copy, so the cost is
// O(len(balances) + len(ops)) instead of one full copy per group.
export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  const result = balances.slice();
  const groups = Math.floor(ops.length / 3);
  for (let g = 0; g < groups; g++) {
    const src = ops[3 * g];
    const dst = ops[3 * g + 1];
    const amount = ops[3 * g + 2];
    if (!inRange(result, src) || !inRange(result, dst) || src === dst) continue;
    const s = Number(src);
    const d = Number(dst);
    if (amount < 1n || amount > result[s]) continue;
    result[s] -= amount;
    result[d] += amount;
  }
  return result;
}

export function richest(balances: bigint[]): bigint {
  if (balances.length === 0) throw new RangeError("richest: balances is empty");
  let best = 0;
  for (let i = 1; i < balances.length; i++) {
    if (balances[i] > balances[best]) best = i;
  }
  return BigInt(best);
}
