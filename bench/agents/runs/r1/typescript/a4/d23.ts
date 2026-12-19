export function balance_index(a: bigint[]): bigint {
  let total = 0n;
  for (const x of a) total += x;
  let left = 0n;
  for (let i = 0; i < a.length; i++) {
    const right = total - left - a[i];
    if (left === right) return BigInt(i);
    left += a[i];
  }
  return -1n;
}
