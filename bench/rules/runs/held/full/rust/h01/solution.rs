use std::collections::VecDeque;

/// Panics on a call that breaks the shared preconditions of `admit` and `peak`.
fn check_log(times: &[i64], window: i64) {
    if window < 1 {
        panic!("window must be >= 1, got {}", window);
    }
    for (i, &t) in times.iter().enumerate() {
        if t < 0 {
            panic!("negative timestamp {} at index {}", t, i);
        }
        if i > 0 && times[i - 1] > t {
            panic!("times not in non-decreasing order at index {}", i);
        }
    }
}

pub fn admit(times: &[i64], window: i64, limit: i64) -> Vec<i64> {
    check_log(times, window);
    if limit < 1 {
        panic!("limit must be >= 1, got {}", limit);
    }
    // Timestamps of admitted requests still inside the current window, oldest first.
    let mut recent: VecDeque<i64> = VecDeque::new();
    let mut out = Vec::with_capacity(times.len());
    for &t in times {
        // t >= 0 and window >= 1, so t - window cannot overflow.
        let cutoff = t - window;
        while let Some(&front) = recent.front() {
            if front <= cutoff {
                recent.pop_front();
            } else {
                break;
            }
        }
        if (recent.len() as i64) < limit {
            recent.push_back(t);
            out.push(1);
        } else {
            out.push(0);
        }
    }
    out
}

pub fn peak(times: &[i64], window: i64) -> i64 {
    check_log(times, window);
    // Two pointers: the best window ends at some request's timestamp.
    let mut best = 0usize;
    let mut start = 0usize;
    for end in 0..times.len() {
        let cutoff = times[end] - window;
        while times[start] <= cutoff {
            start += 1;
        }
        best = best.max(end - start + 1);
    }
    best as i64
}

#[cfg(test)]
mod tests {
    use super::*;

    fn admit_brute(times: &[i64], window: i64, limit: i64) -> Vec<i64> {
        let mut admitted: Vec<i64> = Vec::new();
        let mut out = Vec::new();
        for &t in times {
            let n = admitted.iter().filter(|&&a| a > t - window && a <= t).count() as i64;
            if n < limit { admitted.push(t); out.push(1); } else { out.push(0); }
        }
        out
    }

    fn peak_brute(times: &[i64], window: i64) -> i64 {
        times.iter().map(|&t| times.iter().filter(|&&a| a > t - window && a <= t).count() as i64)
            .max().unwrap_or(0)
    }

    #[test]
    fn spec_examples() {
        assert_eq!(admit(&[0, 1, 2, 3], 3, 2), vec![1, 1, 0, 1]);
        assert_eq!(admit(&[5, 5, 5], 10, 2), vec![1, 1, 0]);
        assert_eq!(admit(&[], 1, 1), Vec::<i64>::new());
        assert_eq!(peak(&[0, 1, 2, 3], 3), 3);
        assert_eq!(peak(&[0, 10, 20], 5), 1);
        assert_eq!(peak(&[], 7), 0);
    }

    #[test]
    fn extremes() {
        assert_eq!(admit(&[0, i64::MAX], i64::MAX, 1), vec![1, 1]);
        assert_eq!(admit(&[0, i64::MAX - 1], i64::MAX, 1), vec![1, 0]);
        assert_eq!(peak(&[0, i64::MAX], i64::MAX), 1);
        assert_eq!(admit(&[3, 3], 1, i64::MAX), vec![1, 1]);
    }

    #[test]
    fn matches_brute_force() {
        let mut seed: u64 = 12345;
        let mut rnd = |m: u64| { seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); (seed >> 33) % m };
        for _ in 0..3000 {
            let n = rnd(15) as usize;
            let mut t = 0i64;
            let mut times = Vec::new();
            for _ in 0..n { t += rnd(4) as i64; times.push(t); }
            let w = rnd(6) as i64 + 1;
            let l = rnd(4) as i64 + 1;
            let copy = times.clone();
            assert_eq!(admit(&times, w, l), admit_brute(&times, w, l));
            assert_eq!(peak(&times, w), peak_brute(&times, w));
            assert_eq!(times, copy);
        }
    }

    #[test] #[should_panic] fn admit_unsorted() { admit(&[2, 1], 3, 1); }
    #[test] #[should_panic] fn admit_negative() { admit(&[-1, 1], 3, 1); }
    #[test] #[should_panic] fn admit_bad_window() { admit(&[1], 0, 1); }
    #[test] #[should_panic] fn admit_bad_limit() { admit(&[1], 1, 0); }
    #[test] #[should_panic] fn admit_bad_window_empty() { admit(&[], 0, 1); }
    #[test] #[should_panic] fn admit_bad_limit_empty() { admit(&[], 1, 0); }
    #[test] #[should_panic] fn peak_unsorted() { peak(&[2, 1], 3); }
    #[test] #[should_panic] fn peak_negative() { peak(&[-5], 3); }
    #[test] #[should_panic] fn peak_bad_window() { peak(&[], 0); }
}
