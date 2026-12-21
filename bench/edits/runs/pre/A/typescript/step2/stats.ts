/** Index of the largest balance; the largest such index on ties. `balances` is non-empty. */
export function richest(balances: bigint[]): bigint {
  let best = 0;
  for (let i = 1; i < balances.length; i++) if (balances[i] >= balances[best]) best = i; // ties: largest index
  return BigInt(best);
}

/** Sum of all balances (0n for an empty list). */
export function total(balances: bigint[]): bigint {
  let sum = 0n;
  for (const b of balances) sum += b;
  return sum;
}
