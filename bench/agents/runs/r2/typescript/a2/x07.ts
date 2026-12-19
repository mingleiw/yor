export function kth_permutation(n: bigint, k: bigint): bigint[] {
  const m = Number(n);
  const fact: bigint[] = [1n];
  for (let i = 1; i <= m; i++) fact.push(fact[i - 1] * BigInt(i));
  const avail: bigint[] = [];
  for (let i = 1; i <= m; i++) avail.push(BigInt(i));
  const res: bigint[] = [];
  let r = k;
  for (let i = m; i >= 1; i--) {
    const f = fact[i - 1];
    const idx = Number(r / f);
    r = r % f;
    res.push(avail[idx]);
    avail.splice(idx, 1);
  }
  return res;
}
