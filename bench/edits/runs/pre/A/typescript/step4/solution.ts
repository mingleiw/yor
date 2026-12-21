import { all_non_negative, valid_move, valid_transfer, valid_withdraw } from "./checks";

export { richest, total } from "./stats";
export { valid_transfer, valid_withdraw } from "./checks";

export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  if (!valid_transfer(balances, src, dst, amount)) throw new Error("invalid transfer");
  const out = balances.slice();
  out[Number(src)] -= amount;
  out[Number(dst)] += amount;
  return out;
}

/** Groups asking for more than this are upstream mistakes; apply_batch skips them (CHANGE.md request 3). */
const BATCH_AMOUNT_LIMIT = 1000000n;

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  const b = balances.slice();
  // valid_transfer = all_non_negative && valid_move. Applying only valid transfers keeps every balance
  // >= 0, so the O(n) half is checked once here instead of per group (keeps apply_batch linear).
  // If the starting balances already hold a negative, no group is a valid transfer, so none is applied.
  if (!all_non_negative(b)) return b;
  for (let g = 0; g + 2 < ops.length; g += 3) {
    const s = ops[g], d = ops[g + 1], a = ops[g + 2];
    if (a <= BATCH_AMOUNT_LIMIT && valid_move(b, s, d, a)) {
      b[Number(s)] -= a;
      b[Number(d)] += a;
    }
  }
  return b;
}

/**
 * Cash withdrawal of `amount` from account `acct` (CHANGE.md, cash desk team). Returns a new list; the input
 * is not changed. Same validity rules as transfer: every balance >= 0, `acct` in range,
 * 1 <= `amount` <= `balances[acct]`; an invalid call throws, like transfer.
 */
export function withdraw(balances: bigint[], acct: bigint, amount: bigint): bigint[] {
  if (!valid_withdraw(balances, acct, amount)) throw new Error("invalid withdrawal");
  const out = balances.slice();
  out[Number(acct)] -= amount;
  return out;
}
