// PROJECT RULES (they apply to every change in this file)
//
// - `admit` and `peak` refuse a bad call loudly (raise an exception / throw / panic) instead of returning: `times` not in non-decreasing order, a negative timestamp, `window < 1`, or (for `admit`) `limit < 1`.
// - Never modify the `times` list the caller passed in (other checks read the same list); keep any working state in lists of your own.
// - `admit` and `peak` are pure: they never print, log or write anything.
// - `admit` and `peak` run in time proportional to len(times); they are called on logs with millions of requests.

function checkTimes(times: bigint[]): void {
  for (let i = 0; i < times.length; i++) {
    const t = times[i];
    if (typeof t !== "bigint") {
      throw new TypeError(`timestamp at index ${i} is not a bigint`);
    }
    if (t < 0n) {
      throw new RangeError(`negative timestamp at index ${i}`);
    }
    if (i > 0 && t < times[i - 1]) {
      throw new RangeError(`times not in non-decreasing order at index ${i}`);
    }
  }
}

function checkWindow(window: bigint): void {
  if (typeof window !== "bigint" || window < 1n) {
    throw new RangeError("window must be >= 1");
  }
}

export function admit(times: bigint[], window: bigint, limit: bigint): bigint[] {
  if (!Array.isArray(times)) {
    throw new TypeError("times must be an array");
  }
  checkWindow(window);
  if (typeof limit !== "bigint" || limit < 1n) {
    throw new RangeError("limit must be >= 1");
  }
  checkTimes(times);

  const n = times.length;
  const result: bigint[] = new Array<bigint>(n);
  // Queue of admitted timestamps (own working state); head marks the front.
  const queue: bigint[] = [];
  let head = 0;
  for (let i = 0; i < n; i++) {
    const t = times[i];
    const lower = t - window; // window is (lower, t]
    while (head < queue.length && queue[head] <= lower) {
      head++;
    }
    // All admitted timestamps so far are <= t because times is non-decreasing.
    const inWindow = BigInt(queue.length - head);
    if (inWindow < limit) {
      queue.push(t);
      result[i] = 1n;
    } else {
      result[i] = 0n;
    }
  }
  return result;
}

export function peak(times: bigint[], window: bigint): bigint {
  if (!Array.isArray(times)) {
    throw new TypeError("times must be an array");
  }
  checkWindow(window);
  checkTimes(times);

  let best = 0;
  let left = 0;
  for (let right = 0; right < times.length; right++) {
    const lower = times[right] - window; // window is (lower, times[right]]
    while (times[left] <= lower) {
      left++;
    }
    const count = right - left + 1;
    if (count > best) {
      best = count;
    }
  }
  return BigInt(best);
}
