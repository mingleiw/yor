export function second_largest(a: bigint[]): bigint {
  if (a.length === 0) return 0n;
  let max = a[0];
  for (const x of a) if (x > max) max = x;
  let found = false;
  let second = 0n;
  for (const x of a) {
    if (x < max && (!found || x > second)) {
      second = x;
      found = true;
    }
  }
  return found ? second : 0n;
}
