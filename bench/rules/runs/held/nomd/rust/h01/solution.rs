use std::collections::VecDeque;

/// Request i is admitted if fewer than `limit` previously admitted requests
/// have a timestamp in (times[i] - window, times[i]].
pub fn admit(times: &[i64], window: i64, limit: i64) -> Vec<i64> {
    let mut out = Vec::with_capacity(times.len());
    // Admitted timestamps still possibly inside the window (non-decreasing).
    let mut q: VecDeque<i64> = VecDeque::new();
    for &t in times {
        // ts is in window iff t - window < ts <= t, i.e. t - ts < window
        // (ts <= t holds because times is non-decreasing). t >= ts >= 0, so
        // t - ts cannot overflow.
        while let Some(&front) = q.front() {
            if t - front >= window {
                q.pop_front();
            } else {
                break;
            }
        }
        if (q.len() as i64) < limit {
            q.push_back(t);
            out.push(1);
        } else {
            out.push(0);
        }
    }
    out
}

/// Largest number of requests in one window (t - window, t] over all t.
pub fn peak(times: &[i64], window: i64) -> i64 {
    let mut best: i64 = 0;
    let mut left = 0usize;
    for right in 0..times.len() {
        let t = times[right];
        while t - times[left] >= window {
            left += 1;
        }
        let count = (right - left + 1) as i64;
        if count > best {
            best = count;
        }
    }
    best
}
