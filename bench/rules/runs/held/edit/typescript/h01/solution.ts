function check(times: bigint[], window: bigint): void {
  if (window < 1n) throw new Error("window must be at least 1");
  let prev = 0n;
  for (const t of times) {
    if (t < 0n) throw new Error("negative timestamp");
    if (t < prev) throw new Error("timestamps out of order");
    prev = t;
  }
}

// Refused requests count toward the limit too: request i is admitted if fewer than
// `limit` of all earlier requests fall in (times[i] - window, times[i]].
export function admit(times: bigint[], window: bigint, limit: bigint): bigint[] {
  check(times, window);
  if (limit < 1n) throw new Error("limit must be at least 1");
  let l = 0;
  const out: bigint[] = [];
  for (let i = 0; i < times.length; i++) {
    const t = times[i];
    while (times[l] <= t - window) l++;
    out.push(BigInt(i - l) < limit ? 1n : 0n);
  }
  return out;
}

export function peak(times: bigint[], window: bigint): bigint {
  check(times, window);
  let best = 0;
  let l = 0;
  for (let r = 0; r < times.length; r++) {
    while (times[l] <= times[r] - window) l++;
    if (r - l + 1 > best) best = r - l + 1;
  }
  return BigInt(best);
}
