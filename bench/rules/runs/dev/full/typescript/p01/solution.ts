
function isValidTransfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): boolean {
  const n = BigInt(balances.length);
  if (src < 0n || src >= n || dst < 0n || dst >= n) return false;
  if (src === dst) return false;
  if (amount < 1n) return false;
  return amount <= balances[Number(src)];
}

function hasNegative(balances: bigint[]): boolean {
  return balances.some((b) => b < 0n);
}

export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  if (hasNegative(balances)) throw new Error("transfer: negative balance in input");
  if (!isValidTransfer(balances, src, dst, amount)) {
    throw new Error("transfer: invalid src, dst or amount");
  }
  const result = balances.slice();
  result[Number(src)] -= amount;
  result[Number(dst)] += amount;
  return result;
}

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  const result = balances.slice();
  // Transfers never create negatives, so if the input has one, no group is ever valid.
  if (hasNegative(result)) return result;
  const groups = Math.floor(ops.length / 3);
  for (let g = 0; g < groups; g++) {
    const src = ops[3 * g];
    const dst = ops[3 * g + 1];
    const amount = ops[3 * g + 2];
    // Mutate our own copy in place (O(1) per group) instead of calling transfer, which copies.
    if (isValidTransfer(result, src, dst, amount)) {
      result[Number(src)] -= amount;
      result[Number(dst)] += amount;
    }
  }
  return result;
}

export function richest(balances: bigint[]): bigint {
  if (balances.length === 0) throw new Error("richest: empty balances");
  let best = 0;
  for (let i = 1; i < balances.length; i++) {
    if (balances[i] > balances[best]) best = i;
  }
  return BigInt(best);
}
