export function perm_rank(p: bigint[]): bigint {
  const n = p.length;
  const seen: boolean[] = new Array(n + 1).fill(false);
  const vals: number[] = [];
  for (const x of p) {
    if (x < 1n || x > BigInt(n)) return -1n;
    const v = Number(x);
    if (seen[v]) return -1n;
    seen[v] = true;
    vals.push(v);
  }
  const fact: bigint[] = [1n];
  for (let i = 1; i <= n; i++) fact.push(fact[i - 1] * BigInt(i));
  const used: boolean[] = new Array(n + 1).fill(false);
  let rank = 0n;
  for (let i = 0; i < n; i++) {
    let smaller = 0;
    for (let v = 1; v < vals[i]; v++) if (!used[v]) smaller++;
    rank += BigInt(smaller) * fact[n - 1 - i];
    used[vals[i]] = true;
  }
  return rank;
}
