export function min_raggedness(lens: bigint[], width: bigint): bigint {
  const n = lens.length;
  if (n === 0) return 0n;
  for (const l of lens) if (l > width) return -1n;
  // dp[i] = min cost to lay out words i..n-1
  const dp: bigint[] = new Array<bigint>(n + 1).fill(0n);
  dp[n] = 0n;
  for (let i = n - 1; i >= 0; i--) {
    let best: bigint | null = null;
    let len = -1n;
    for (let j = i; j < n; j++) {
      len += lens[j] + 1n;
      if (len > width) break;
      let cost: bigint;
      if (j === n - 1) cost = 0n;
      else {
        const sl = width - len;
        cost = sl * sl + dp[j + 1];
      }
      if (best === null || cost < best) best = cost;
    }
    dp[i] = best as bigint;
  }
  return dp[0];
}
