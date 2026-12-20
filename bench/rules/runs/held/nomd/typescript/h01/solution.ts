function checkLog(times: bigint[], window: bigint): void {
  if (window < 1n) throw new RangeError("window must be >= 1");
  for (let i = 0; i < times.length; i++) {
    if (times[i] < 0n) throw new RangeError("timestamps must be >= 0");
    if (i > 0 && times[i] < times[i - 1]) throw new RangeError("times must be non-decreasing");
  }
}

export function admit(times: bigint[], window: bigint, limit: bigint): bigint[] {
  checkLog(times, window);
  if (limit < 1n) throw new RangeError("limit must be >= 1");
  const admitted: bigint[] = []; // timestamps of admitted requests, non-decreasing
  let head = 0; // admitted[head..] are those still possibly in the window
  const out: bigint[] = [];
  for (const t of times) {
    const lo = t - window; // window is (lo, t]
    while (head < admitted.length && admitted[head] <= lo) head++;
    const inWindow = BigInt(admitted.length - head);
    if (inWindow < limit) {
      admitted.push(t);
      out.push(1n);
    } else {
      out.push(0n);
    }
  }
  return out;
}

export function peak(times: bigint[], window: bigint): bigint {
  checkLog(times, window);
  let best = 0;
  let l = 0;
  for (let r = 0; r < times.length; r++) {
    const lo = times[r] - window;
    while (times[l] <= lo) l++;
    const c = r - l + 1;
    if (c > best) best = c;
  }
  return BigInt(best);
}
