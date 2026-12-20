// PROJECT RULES (they apply to every change in this file)
//
// - `admit` and `peak` refuse a bad call loudly (raise an exception / throw / panic) instead of returning: `times` not in non-decreasing order, a negative timestamp, `window < 1`, or (for `admit`) `limit < 1`.
// - Never modify the `times` list the caller passed in (other checks read the same list); keep any working state in lists of your own.
// - `admit` and `peak` are pure: they never print, log or write anything.
// - `admit` and `peak` run in time proportional to len(times); they are called on logs with millions of requests.

use std::collections::VecDeque;

fn check_times(times: &[i64]) {
    let mut prev: i64 = 0;
    for (i, &t) in times.iter().enumerate() {
        if t < 0 {
            panic!("negative timestamp at index {}", i);
        }
        if i > 0 && t < prev {
            panic!("times not in non-decreasing order at index {}", i);
        }
        prev = t;
    }
}

pub fn admit(times: &[i64], window: i64, limit: i64) -> Vec<i64> {
    if window < 1 {
        panic!("window must be >= 1");
    }
    if limit < 1 {
        panic!("limit must be >= 1");
    }
    check_times(times);
    let mut out: Vec<i64> = Vec::with_capacity(times.len());
    // Timestamps of admitted requests still inside the current window (sorted, since times is sorted).
    let mut admitted: VecDeque<i64> = VecDeque::new();
    for &t in times {
        // t >= 0 and window >= 1, so t - window cannot overflow.
        let lo = t - window;
        while let Some(&a) = admitted.front() {
            if a <= lo {
                admitted.pop_front();
            } else {
                break;
            }
        }
        if (admitted.len() as i64) < limit {
            admitted.push_back(t);
            out.push(1);
        } else {
            out.push(0);
        }
    }
    out
}

pub fn peak(times: &[i64], window: i64) -> i64 {
    if window < 1 {
        panic!("window must be >= 1");
    }
    check_times(times);
    let mut best: i64 = 0;
    let mut left: usize = 0;
    for (i, &t) in times.iter().enumerate() {
        let lo = t - window;
        while times[left] <= lo {
            left += 1;
        }
        let count = (i - left + 1) as i64;
        if count > best {
            best = count;
        }
    }
    best
}
