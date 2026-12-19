export function count_inversions(a: bigint[]): bigint {
  let count = 0n;
  for (let i = 0; i < a.length; i++) {
    for (let j = i + 1; j < a.length; j++) {
      if (a[i] > a[j]) count += 1n;
    }
  }
  return count;
}
