export function perm_rank(p: bigint[]): bigint {
  const n = p.length;
  const seen: boolean[] = new Array(n + 1).fill(false);
  for (const x of p) {
    if (x < 1n || x > BigInt(n)) return -1n;
    const i = Number(x);
    if (seen[i]) return -1n;
    seen[i] = true;
  }
  const fact: bigint[] = [1n];
  for (let i = 1; i <= n; i++) fact.push(fact[i - 1] * BigInt(i));
  const used: boolean[] = new Array(n + 1).fill(false);
  let rank = 0n;
  for (let i = 0; i < n; i++) {
    const v = Number(p[i]);
    let smaller = 0;
    for (let u = 1; u < v; u++) if (!used[u]) smaller++;
    rank += BigInt(smaller) * fact[n - 1 - i];
    used[v] = true;
  }
  return rank;
}
