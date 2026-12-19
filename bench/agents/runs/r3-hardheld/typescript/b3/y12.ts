export function min_max_partition(a: bigint[], k: bigint): bigint {
  const n = a.length;
  const K = Number(k);
  const pre: bigint[] = [0n];
  for (const x of a) pre.push(pre[pre.length - 1] + x);
  const INF = -1n; // sentinel for unreachable
  // dp[j][i]: best max for first i elements in j parts
  let prev: bigint[] = new Array(n + 1).fill(INF);
  prev[0] = 0n;
  for (let j = 1; j <= K; j++) {
    const cur: bigint[] = new Array(n + 1).fill(INF);
    for (let i = j; i <= n; i++) {
      let best = INF;
      for (let t = j - 1; t < i; t++) {
        if (prev[t] === INF) continue;
        const seg = pre[i] - pre[t];
        const v = prev[t] > seg ? prev[t] : seg;
        if (best === INF || v < best) best = v;
      }
      cur[i] = best;
    }
    prev = cur;
  }
  return prev[n];
}
