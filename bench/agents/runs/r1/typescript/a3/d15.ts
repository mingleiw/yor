export function kth_smallest(a: bigint[], k: bigint): bigint {
  const s = [...a].sort((x, y) => (x < y ? -1 : x > y ? 1 : 0));
  return s[Number(k) - 1];
}
