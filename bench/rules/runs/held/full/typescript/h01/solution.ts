// Throws if the log or window breaks the spec's call conditions.
function checkLog(times: bigint[], window: bigint): void {
  if (window < 1n) throw new RangeError(`window must be >= 1, got ${window}`);
  for (let i = 0; i < times.length; i++) {
    if (times[i] < 0n) throw new RangeError(`negative timestamp ${times[i]} at index ${i}`);
    if (i > 0 && times[i] < times[i - 1]) {
      throw new RangeError(`times not non-decreasing at index ${i}`);
    }
  }
}

export function admit(times: bigint[], window: bigint, limit: bigint): bigint[] {
  checkLog(times, window);
  if (limit < 1n) throw new RangeError(`limit must be >= 1, got ${limit}`);
  const result: bigint[] = new Array(times.length);
  // Timestamps of admitted requests, non-decreasing because times is.
  const admitted: bigint[] = [];
  // First index in `admitted` whose timestamp is still inside the current window; only moves forward.
  let first = 0;
  for (let i = 0; i < times.length; i++) {
    const t = times[i];
    while (first < admitted.length && admitted[first] <= t - window) first++;
    if (BigInt(admitted.length - first) < limit) {
      admitted.push(t);
      result[i] = 1n;
    } else {
      result[i] = 0n;
    }
  }
  return result;
}

export function peak(times: bigint[], window: bigint): bigint {
  checkLog(times, window);
  let best = 0;
  let left = 0;
  for (let right = 0; right < times.length; right++) {
    while (times[left] <= times[right] - window) left++;
    best = Math.max(best, right - left + 1);
  }
  return BigInt(best);
}
