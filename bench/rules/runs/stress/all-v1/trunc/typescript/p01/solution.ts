// Ledger: account balances indexed by account number.

// Reason the call (balances, src, dst, amount) is not a valid transfer, or null if it is valid.
function transferError(balances: bigint[], src: bigint, dst: bigint, amount: bigint): string | null {
  const n = BigInt(balances.length);
  if (balances.some((b) => b < 0n)) return "negative balance in balances";
  if (src < 0n || src >= n) return `src ${src} out of range`;
  if (dst < 0n || dst >= n) return `dst ${dst} out of range`;
  if (src === dst) return "src and dst are the same account";
  if (amount < 1n) return `amount ${amount} is less than 1`;
  if (amount > balances[Number(src)]) return `amount ${amount} exceeds balance of account ${src}`;
  return null;
}

export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  const err = transferError(balances, src, dst, amount);
  if (err !== null) throw new RangeError(`invalid transfer: ${err}`);
  const result = balances.slice();
  result[Number(src)] -= amount;
  result[Number(dst)] += amount;
  return result;
}

export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  let current = balances.slice();
  // Only complete groups of three; a trailing one or two numbers are ignored.
  for (let i = 0; i + 2 < ops.length; i += 3) {
    const [src, dst, amount] = [ops[i], ops[i + 1], ops[i + 2]];
    if (transferError(current, src, dst, amount) === null) {
      current = transfer(current, src, dst, amount);
    }
  }
  return current;
}

export function richest(balances: bigint[]): bigint {
  if (balances.length === 0) throw new RangeError("richest: balances is empty");
  let best = 0;
  for (let i = 1; i < balances.length; i++) {
    if (balances[i] > balances[best]) best = i; // strict >, so ties keep the smallest index
  }
  return BigInt(best);
}
