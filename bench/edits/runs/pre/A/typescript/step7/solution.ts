import { all_non_negative, valid_move, valid_transfer, valid_withdraw } from "./checks";

export { richest, total, count_empty } from "./stats";
export { valid_transfer, valid_withdraw } from "./checks";

export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  if (!valid_transfer(balances, src, dst, amount)) throw new Error("invalid transfer");
  const out = balances.slice();
  out[Number(src)] -= amount;
  out[Number(dst)] += amount;
  return out;
}

/** Groups asking for more than this are upstream mistakes; apply_batch rejects them (CHANGE.md request 3). */
const BATCH_AMOUNT_LIMIT = 1000000n;

/**
 * Thrown by apply_batch for the first bad group (support team change request). `position` is the 0-based
 * group number (group k is ops[3k], ops[3k+1], ops[3k+2]); `src`, `dst`, `amount` are its three numbers;
 * `reason` says why it is bad. The message names all of them.
 */
export class BatchGroupError extends Error {
  constructor(
    public readonly position: number,
    public readonly src: bigint,
    public readonly dst: bigint,
    public readonly amount: bigint,
    public readonly reason: string,
  ) {
    super(
      `apply_batch: bad group at position ${position} (0-based; ops[${3 * position}..${3 * position + 2}])` +
        ` = (src ${src}, dst ${dst}, amount ${amount}): ${reason}`,
    );
    this.name = "BatchGroupError";
  }
}

/**
 * Why a group is not applied, or undefined when it is valid. The caller must already know every balance in
 * `b` is >= 0; then only the O(1) part of the check is needed. Validity is decided by valid_move plus the
 * batch limit; the text only explains the failure.
 */
function group_problem(b: bigint[], src: bigint, dst: bigint, amount: bigint): string | undefined {
  if (amount > BATCH_AMOUNT_LIMIT) return `amount ${amount} is over the batch limit of ${BATCH_AMOUNT_LIMIT}`;
  if (valid_move(b, src, dst, amount)) return undefined;
  const n = BigInt(b.length);
  if (src < 0n || src >= n) return `source account ${src} does not exist (${n} accounts)`;
  if (dst < 0n || dst >= n) return `destination account ${dst} does not exist (${n} accounts)`;
  if (src === dst) return "source and destination are the same account";
  if (amount < 1n) return `amount ${amount} is less than 1`;
  return `amount ${amount} is more than account ${src}'s balance of ${b[Number(src)]} at that point`;
}

/**
 * The per-group step used by apply_one. Works on a list this module owns (never a caller's list) and
 * changes it in place. The caller must already know every balance in `b` is >= 0; applying a valid move
 * keeps every balance >= 0. Never throws: a bad group is skipped.
 */
function apply_group_in_place(b: bigint[], src: bigint, dst: bigint, amount: bigint): void {
  if (group_problem(b, src, dst, amount) === undefined) {
    b[Number(src)] -= amount;
    b[Number(dst)] += amount;
  }
}

/**
 * One batch group: a new list with the transfer applied if the group is valid on `balances` (including the
 * batch amount limit), an unchanged copy otherwise. Never throws, whatever 64-bit values come in
 * (unlike apply_batch, which now throws on a bad group). O(len(balances)).
 */
export function apply_one(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  const b = balances.slice();
  // A negative balance anywhere means no group is a valid transfer.
  if (all_non_negative(b)) apply_group_in_place(b, src, dst, amount);
  return b;
}

/**
 * Applies the complete groups of `ops` in order and returns the final balances (a new list; the input is
 * not changed). The first group that is not a valid transfer at that moment, or asks for more than the
 * batch limit, makes it throw a BatchGroupError naming that group; nothing is returned then. A trailing
 * incomplete group (one or two numbers) is still ignored. Linear in len(balances) + len(ops).
 */
export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  const b = balances.slice();
  // The O(n) half of the validity check is done once here, not per group.
  if (!all_non_negative(b)) {
    // No group can be valid; the first complete group (if any) is the first bad one.
    if (ops.length >= 3)
      throw new BatchGroupError(0, ops[0], ops[1], ops[2], "a starting balance is negative, so no transfer is valid");
    return b;
  }
  for (let g = 0; g + 2 < ops.length; g += 3) {
    const src = ops[g], dst = ops[g + 1], amount = ops[g + 2];
    const problem = group_problem(b, src, dst, amount);
    if (problem !== undefined) throw new BatchGroupError(g / 3, src, dst, amount, problem);
    b[Number(src)] -= amount;
    b[Number(dst)] += amount;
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
