
// No @types/node available offline; apply_batch logs refusals, so declare the one global it uses.
declare const console: { log(...args: unknown[]): void };

const HOUSE = 0n;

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

// Fee apply_batch charges a group: 1 to the house account, 0 when the house is src or dst.
function batchFee(src: bigint, dst: bigint): bigint {
  return src === HOUSE || dst === HOUSE ? 0n : 1n;
}

export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  if (hasNegative(balances)) throw new Error("transfer: negative balance in input");
  if (!isValidTransfer(balances, src, dst, amount)) {
    throw new Error("transfer: invalid src, dst or amount");
  }
  const out = balances.slice();
  out[Number(src)] -= amount;
  out[Number(dst)] += amount;
  return out;
}

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  // Work on one copy, mutating in place, so the whole batch is O(len(balances) + len(ops)).
  const out = balances.slice();
  // A transfer is only valid when every balance is >= 0; valid transfers keep it so,
  // so if the input starts with a negative balance every group is refused.
  const startsNegative = hasNegative(out);
  const groups = Math.floor(ops.length / 3);
  for (let g = 0; g < groups; g++) {
    const src = ops[3 * g];
    const dst = ops[3 * g + 1];
    const amount = ops[3 * g + 2];
    // Validity uses amount + fee, so src always covers both and no balance goes negative.
    const fee = batchFee(src, dst);
    if (startsNegative || !isValidTransfer(out, src, dst, amount + fee)) {
      console.log(`REFUSED ${src} ${dst} ${amount}`);
      continue;
    }
    out[Number(src)] -= amount + fee;
    out[Number(dst)] += amount;
    out[Number(HOUSE)] += fee;
  }
  return out;
}

export function richest(balances: bigint[]): bigint {
  if (balances.length === 0) throw new Error("richest: empty balances");
  let best = 0;
  for (let i = 1; i < balances.length; i++) {
    if (balances[i] > balances[best]) best = i;
  }
  return BigInt(best);
}
