use std::io::Write;

/// Builds `{name="..."}` with every `"` (34) and `\` (92) from `name` escaped by a leading `\`.
pub fn metric_query(name: &[i64]) -> Vec<i64> {
    let mut out: Vec<i64> = Vec::with_capacity(name.len() + 10);
    out.extend("{name=\"".bytes().map(|b| b as i64));
    for &c in name {
        if c == 34 || c == 92 {
            out.push(92);
        }
        out.push(c);
    }
    out.extend("\"}".bytes().map(|b| b as i64));
    out
}

/// Logs the view (user id only, never the path) and returns the number of non-empty `/`-separated parts.
pub fn track_view(user_id: i64, path: &[i64]) -> i64 {
    // Ignore write errors (e.g. closed stdout): this function must never fail.
    let _ = writeln!(std::io::stdout(), "view user={}", user_id);
    path.split(|&c| c == 47).filter(|part| !part.is_empty()).count() as i64
}

/// Shrinks `points` to at most `max_points` bucket averages (rounded down). Panics on a bad call.
pub fn downsample(points: &[i64], max_points: i64) -> Vec<i64> {
    if max_points < 1 {
        panic!("downsample: max_points must be >= 1, got {}", max_points);
    }
    const LIMIT: i64 = 1_000_000_000_000;
    for (i, &p) in points.iter().enumerate() {
        if !(0..LIMIT).contains(&p) {
            panic!("downsample: point {} out of range 0..10^12: {}", i, p);
        }
    }
    let n = points.len() as i128;
    let m = max_points as i128;
    if n <= m {
        return points.to_vec();
    }
    // i128 avoids overflow in b*n and in bucket sums.
    (0..m)
        .map(|b| {
            let lo = (b * n / m) as usize;
            let hi = ((b + 1) * n / m) as usize;
            let sum: i128 = points[lo..hi].iter().map(|&p| p as i128).sum();
            (sum / (hi - lo) as i128) as i64
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    fn s(t: &str) -> Vec<i64> { t.bytes().map(|b| b as i64).collect() }

    #[test]
    fn examples() {
        assert_eq!(metric_query(&s("http.p99")), s("{name=\"http.p99\"}"));
        assert_eq!(metric_query(&s("a\"b")), s("{name=\"a\\\"b\"}"));
        assert_eq!(metric_query(&s("a\\b")), s("{name=\"a\\\\b\"}"));
        assert_eq!(metric_query(&[i64::MIN, i64::MAX]).len(), 11);
        assert_eq!(track_view(4821, &s("/shop//shoes/42/")), 3);
        assert_eq!(track_view(-1, &[]), 0);
        assert_eq!(track_view(1, &[i64::MIN, 47, i64::MAX]), 2);
        assert_eq!(downsample(&[1, 2, 3, 4, 10], 2), vec![1, 5]);
        assert_eq!(downsample(&[7, 8], 5), vec![7, 8]);
        assert_eq!(downsample(&[999_999_999_999; 7], 3), vec![999_999_999_999; 3]);
    }
    #[test] #[should_panic] fn bad_max() { downsample(&[1], 0); }
    #[test] #[should_panic] fn bad_point() { downsample(&[1, -1], 5); }
    #[test] #[should_panic] fn big_point() { downsample(&[1_000_000_000_000], 5); }
}
