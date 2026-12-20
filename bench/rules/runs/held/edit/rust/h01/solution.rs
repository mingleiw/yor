fn check(times: &[i64], window: i64) {
    assert!(window >= 1, "window must be at least 1");
    let mut prev = 0i64;
    for &t in times {
        assert!(t >= 0, "negative timestamp");
        assert!(t >= prev, "timestamps out of order");
        prev = t;
    }
}

/// Request `i` is admitted if fewer than `limit` of the earlier requests in the log
/// (admitted or refused) have a timestamp in `(times[i] - window, times[i]]`.
pub fn admit(times: &[i64], window: i64, limit: i64) -> Vec<i64> {
    check(times, window);
    assert!(limit >= 1, "limit must be at least 1");
    // `p` is the first earlier request still inside the window; times are sorted,
    // so the earlier requests in the window are exactly indices p..i.
    let mut p = 0usize;
    let mut out = Vec::with_capacity(times.len());
    for (i, &t) in times.iter().enumerate() {
        while p < i && times[p] <= t - window {
            p += 1;
        }
        if ((i - p) as i64) < limit {
            out.push(1);
        } else {
            out.push(0);
        }
    }
    out
}

pub fn peak(times: &[i64], window: i64) -> i64 {
    check(times, window);
    let mut best = 0usize;
    let mut l = 0usize;
    for r in 0..times.len() {
        while times[l] <= times[r] - window {
            l += 1;
        }
        if r - l + 1 > best {
            best = r - l + 1;
        }
    }
    best as i64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn admit_counts_refused_requests() {
        assert_eq!(admit(&[0, 1, 2, 3], 3, 2), vec![1, 1, 0, 0]);
        assert_eq!(admit(&[5, 5, 5], 10, 2), vec![1, 1, 0]);
        assert_eq!(admit(&[], 5, 1), Vec::<i64>::new());
        assert_eq!(admit(&[0, 1, 2, 3, 10], 3, 2), vec![1, 1, 0, 0, 1]);
        assert_eq!(admit(&[0, 0, 0, 0], 1, 3), vec![1, 1, 1, 0]);
        assert_eq!(admit(&[0, 5, 10], 5, 1), vec![1, 1, 1]);
    }

    #[test]
    fn admit_does_not_modify_input() {
        let times = vec![0, 1, 2, 3];
        let copy = times.clone();
        let _ = admit(&times, 3, 2);
        assert_eq!(times, copy);
    }

    #[test]
    fn peak_examples() {
        assert_eq!(peak(&[0, 1, 2, 3], 3), 3);
        assert_eq!(peak(&[0, 10, 20], 5), 1);
        assert_eq!(peak(&[], 7), 0);
    }

    #[test]
    #[should_panic]
    fn admit_rejects_out_of_order() {
        admit(&[5, 4], 3, 2);
    }

    #[test]
    #[should_panic]
    fn peak_rejects_out_of_order() {
        peak(&[5, 4], 3);
    }

    #[test]
    #[should_panic]
    fn admit_rejects_negative() {
        admit(&[-1, 0], 3, 2);
    }

    #[test]
    #[should_panic]
    fn admit_rejects_bad_limit() {
        admit(&[0], 3, 0);
    }

    #[test]
    #[should_panic]
    fn peak_rejects_bad_window() {
        peak(&[0], 0);
    }
}
