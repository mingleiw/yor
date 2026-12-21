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

/**
 * The per-group step shared by apply_one and apply_batch. Works on a list this module owns (never a
 * caller's list) and changes it in place. The caller must already know every balance in `b` is >= 0;
 * then only the O(1) part of the check is needed, and applying a valid move keeps every balance >= 0.
 * Never throws: a group that is not a valid move, or asks for more than the batch limit, is skipped.
 */
function apply_group_in_place(b: bigint[], src: bigint, dst: bigint, amount: bigint): void {
  if (amount <= BATCH_AMOUNT_LIMIT && valid_move(b, src, dst, amount)) {
    b[Number(src)] -= amount;
    b[Number(dst)] += amount;
  }
}

/**
 * One batch group, applied the way apply_batch applies it: a new list with the transfer applied if the
 * group is valid on `balances` (including the batch amount limit), an unchanged copy otherwise.
 * Never throws, whatever 64-bit values come in. O(len(balances)).
 */
export function apply_one(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  const b = balances.slice();
  // A negative balance anywhere means no group is a valid transfer.
  if (all_non_negative(b)) apply_group_in_place(b, src, dst, amount);
  return b;
}

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  const b = balances.slice();
  // The O(n) half of the validity check is done once here, not per group, and the working list is
  // updated in place per group (via the same step apply_one uses), so apply_batch stays linear.
  if (!all_non_negative(b)) return b;
  for (let g = 0; g + 2 < ops.length; g += 3) apply_group_in_place(b, ops[g], ops[g + 1], ops[g + 2]);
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
