export function count_distinct_sorted(a: bigint[]): bigint {
  let c = 0n;
  for (let i = 0; i < a.length; i++) {
    if (i === 0 || a[i] !== a[i - 1]) c++;
  }
  return c;
}
