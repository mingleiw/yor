export function majority(a: bigint[]): bigint {
  const counts = new Map<bigint, number>();
  for (const x of a) {
    const c = (counts.get(x) ?? 0) + 1;
    counts.set(x, c);
    if (2 * c > a.length) return x;
  }
  return -1n;
}
