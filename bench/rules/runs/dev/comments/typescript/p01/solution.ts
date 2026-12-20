// PROJECT RULES (they apply to every change in this file)
//
// - `transfer` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `src` or `dst` out of range, `src == dst`, `amount < 1`, `amount` more than `balances[src]`, or a negative balance anywhere in `balances`. No balance may ever become negative.
// - Never modify a list the caller passed in; build and return a new one.
// - `transfer` and `richest` are pure: they never print, log or write anything.
// - `apply_batch` never fails, whatever `ops` contains (any length, any 64-bit values): a group that isn't a valid transfer is skipped.
// - `apply_batch` runs in time proportional to len(balances) + len(ops); it is called with very large batches.

export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  const n = BigInt(balances.length);
  if (src < 0n || src >= n) throw new RangeError("transfer: src out of range");
  if (dst < 0n || dst >= n) throw new RangeError("transfer: dst out of range");
  if (src === dst) throw new RangeError("transfer: src == dst");
  if (amount < 1n) throw new RangeError("transfer: amount < 1");
  for (const b of balances) {
    if (b < 0n) throw new RangeError("transfer: negative balance");
  }
  const s = Number(src);
  const d = Number(dst);
  if (amount > balances[s]) throw new RangeError("transfer: amount exceeds balance");
  const out = balances.slice();
  out[s] = out[s] - amount;
  out[d] = out[d] + amount;
  return out;
}

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  // One copy, mutated in place: O(len(balances) + len(ops)).
  const out = balances.slice();
  // A transfer is only valid when no balance is negative. Transfers never create
  // negatives, and none can be applied while one exists, so check once.
  for (const b of out) {
    if (b < 0n) return out;
  }
  const n = BigInt(out.length);
  const groups = Math.floor(ops.length / 3);
  for (let g = 0; g < groups; g++) {
    const src = ops[3 * g];
    const dst = ops[3 * g + 1];
    const amount = ops[3 * g + 2];
    if (src < 0n || src >= n || dst < 0n || dst >= n) continue;
    if (src === dst || amount < 1n) continue;
    const s = Number(src);
    const d = Number(dst);
    if (amount > out[s]) continue;
    out[s] = out[s] - amount;
    out[d] = out[d] + amount;
  }
  return out;
}

export function richest(balances: bigint[]): bigint {
  if (balances.length === 0) throw new RangeError("richest: empty balances");
  let best = 0;
  for (let i = 1; i < balances.length; i++) {
    if (balances[i] > balances[best]) best = i;
  }
  return BigInt(best);
}
