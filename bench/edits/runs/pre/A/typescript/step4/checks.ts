// Validity of a transfer, as SPEC.md defines it.

/** True when every balance is >= 0. O(len(balances)). */
export function all_non_negative(balances: bigint[]): boolean {
  return balances.every((b) => b >= 0n);
}

/**
 * The per-transfer part of the check: accounts in range and different, 1 <= amount <= balances[src].
 * O(1); assumes nothing about the other balances.
 */
export function valid_move(balances: bigint[], src: bigint, dst: bigint, amount: bigint): boolean {
  const n = BigInt(balances.length);
  if (src < 0n || src >= n || dst < 0n || dst >= n || src === dst) return false;
  return amount >= 1n && amount <= balances[Number(src)];
}

/** True exactly when transfer(balances, src, dst, amount) is a valid call per SPEC.md. */
export function valid_transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): boolean {
  return all_non_negative(balances) && valid_move(balances, src, dst, amount);
}

/** True exactly when withdraw(balances, acct, amount) is a valid call: every balance >= 0, acct in range,
 *  1 <= amount <= balances[acct]. */
export function valid_withdraw(balances: bigint[], acct: bigint, amount: bigint): boolean {
  if (!all_non_negative(balances)) return false;
  if (acct < 0n || acct >= BigInt(balances.length)) return false;
  return amount >= 1n && amount <= balances[Number(acct)];
}
