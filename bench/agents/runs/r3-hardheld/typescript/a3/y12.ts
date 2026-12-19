export function min_max_partition(a: bigint[], k: bigint): bigint {
  const n = a.length;
  const K = Number(k);
  const pre: bigint[] = [0n];
  for (let i = 0; i < n; i++) pre.push(pre[i] + a[i]);
  // dp[j][i]: min possible max part sum splitting first i elements into j non-empty parts
  const INF = -1n; // sentinel for impossible
  let prev: bigint[] = new Array<bigint>(n + 1).fill(INF);
  prev[0] = 0n;
  for (let j = 1; j <= K; j++) {
    const cur: bigint[] = new Array<bigint>(n + 1).fill(INF);
    for (let i = j; i <= n; i++) {
      let best = INF;
      for (let p = j - 1; p < i; p++) {
        if (prev[p] === INF) continue;
        const s = pre[i] - pre[p];
        const v = prev[p] > s ? prev[p] : s;
        if (best === INF || v < best) best = v;
      }
      cur[i] = best;
    }
    prev = cur;
  }
  return prev[n];
}
