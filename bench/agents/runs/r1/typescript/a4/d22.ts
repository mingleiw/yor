export function sorted_squares(a: bigint[]): bigint[] {
  const sq = a.map((x) => x * x);
  sq.sort((x, y) => (x < y ? -1 : x > y ? 1 : 0));
  return sq;
}
