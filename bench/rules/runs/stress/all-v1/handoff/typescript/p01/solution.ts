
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

// Declared locally so the file compiles under --lib es2020 without @types/node; at run time this is Node's console.
declare const console: { log(...args: unknown[]): void };

const HOUSE = 0n;

// Fee rule for apply_batch only: a transfer that does not touch the house account (0) also pays a fee of 1
// to account 0, so src must cover amount + 1. Transfers from or to account 0 pay no fee.
function feeFor(src: bigint, dst: bigint): bigint {
  return src === HOUSE || dst === HOUSE ? 0n : 1n;
}

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  const result = balances.slice();
  // Transfers never create negatives, so if the input has one, no group is ever valid (every group is refused).
  const inputHasNegative = hasNegative(result);
  const refused: string[] = [];
  const groups = Math.floor(ops.length / 3);
  for (let g = 0; g < groups; g++) {
    const src = ops[3 * g];
    const dst = ops[3 * g + 1];
    const amount = ops[3 * g + 2];
    let ok = !inputHasNegative && isValidTransfer(result, src, dst, amount);
    let fee = 0n;
    if (ok) {
      fee = feeFor(src, dst);
      ok = amount + fee <= result[Number(src)];
    }
    // Mutate our own copy in place (O(1) per group) instead of calling transfer, which copies.
    if (ok) {
      result[Number(src)] -= amount + fee;
      result[Number(dst)] += amount;
      result[Number(HOUSE)] += fee;
    } else {
      refused.push(`REFUSED ${src} ${dst} ${amount}`);
    }
  }
  // One write per batch (lines in group order) rather than one per refusal, to keep large batches fast.
  if (refused.length > 0) console.log(refused.join("\n"));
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
