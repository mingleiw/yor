function isValidTransfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): boolean {
  const n = BigInt(balances.length);
  if (src < 0n || src >= n || dst < 0n || dst >= n || src === dst) return false;
  for (const b of balances) if (b < 0n) return false;
  if (amount < 1n || amount > balances[Number(src)]) return false;
  return true;
}

export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  if (!isValidTransfer(balances, src, dst, amount)) {
    throw new RangeError("transfer: invalid call (see SPEC preconditions)");
  }
  const out = balances.slice();
  out[Number(src)] -= amount;
  out[Number(dst)] += amount;
  return out;
}

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  let cur = balances.slice();
  const groups = Math.floor(ops.length / 3);
  for (let g = 0; g < groups; g++) {
    const src = ops[3 * g], dst = ops[3 * g + 1], amount = ops[3 * g + 2];
    if (isValidTransfer(cur, src, dst, amount)) {
      cur = transfer(cur, src, dst, amount);
    }
  }
  return cur;
}

export function richest(balances: bigint[]): bigint {
  if (balances.length === 0) throw new RangeError("richest: empty list");
  let best = 0;
  for (let i = 1; i < balances.length; i++) {
    if (balances[i] > balances[best]) best = i;
  }
  return BigInt(best);
}
