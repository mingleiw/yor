export function count_close_pairs(a: bigint[], d: bigint): bigint {
  const n = a.length;
  if (n < 2) return 0n;
  let count = 0n;
  let i = 0;
  for (let j = 0; j < n; j++) {
    while (a[j] - a[i] > d) i++;
    count += BigInt(j - i);
  }
  return count;
}
