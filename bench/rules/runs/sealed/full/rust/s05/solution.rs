
use std::io::Write;

const QUOTE: i64 = 34;
const BACKSLASH: i64 = 92;
const SLASH: i64 = 47;
const MAX_POINT: i64 = 1_000_000_000_000; // exclusive upper bound for a point

/// Builds `{name="..."}` with every `"` and `\` from `name` escaped by a `\`.
pub fn metric_query(name: &[i64]) -> Vec<i64> {
    let mut out: Vec<i64> = "{name=\"".bytes().map(i64::from).collect();
    out.reserve(name.len() + 2);
    for &c in name {
        if c == QUOTE || c == BACKSLASH {
            out.push(BACKSLASH);
        }
        out.push(c);
    }
    out.extend("\"}".bytes().map(i64::from));
    out
}

/// Logs the view (user id only, never the path) and returns the path depth.
pub fn track_view(user_id: i64, path: &[i64]) -> i64 {
    // Ignore write errors (e.g. closed stdout) so this never fails.
    let _ = writeln!(std::io::stdout(), "view user={}", user_id);
    path.split(|&c| c == SLASH).filter(|part| !part.is_empty()).count() as i64
}

/// Shrinks `points` to at most `max_points` bucket averages (rounded down).
/// Panics on `max_points < 1` or a point outside 0..10^12.
pub fn downsample(points: &[i64], max_points: i64) -> Vec<i64> {
    if max_points < 1 {
        panic!("downsample: max_points must be >= 1, got {}", max_points);
    }
    if let Some(&p) = points.iter().find(|&&p| !(0..MAX_POINT).contains(&p)) {
        panic!("downsample: point {} outside 0..10^12", p);
    }
    let n = points.len() as u128;
    let m = max_points as u128;
    if n <= m {
        return points.to_vec();
    }
    // Here m < n, so every bucket holds at least one point.
    (0..m)
        .map(|b| {
            let lo = (b * n / m) as usize;
            let hi = ((b + 1) * n / m) as usize;
            let bucket = &points[lo..hi];
            let sum: i128 = bucket.iter().map(|&p| p as i128).sum();
            (sum / bucket.len() as i128) as i64
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn t(s: &str) -> Vec<i64> {
        s.bytes().map(i64::from).collect()
    }

    #[test]
    fn metric_query_examples() {
        assert_eq!(metric_query(&t("http.p99")), t("{name=\"http.p99\"}"));
        assert_eq!(metric_query(&t("a\"b")), t("{name=\"a\\\"b\"}"));
        assert_eq!(metric_query(&t("a\\b")), t("{name=\"a\\\\b\"}"));
        assert_eq!(metric_query(&[]), t("{name=\"\"}"));
        assert_eq!(metric_query(&[i64::MIN, -1, i64::MAX]).len(), 7 + 3 + 2);
    }

    #[test]
    fn track_view_examples() {
        assert_eq!(track_view(4821, &t("/shop//shoes/42/")), 3);
        assert_eq!(track_view(i64::MIN, &[]), 0);
        assert_eq!(track_view(1, &t("///")), 0);
        assert_eq!(track_view(1, &[i64::MAX, 47, i64::MIN]), 2);
    }

    #[test]
    fn downsample_examples() {
        assert_eq!(downsample(&[1, 2, 3, 4, 10], 2), vec![1, 5]);
        assert_eq!(downsample(&[7, 8], 5), vec![7, 8]);
        assert_eq!(downsample(&[7, 8], i64::MAX), vec![7, 8]);
        assert_eq!(downsample(&[5, 6, 7], 1), vec![6]);
        let big = vec![999_999_999_999i64; 10];
        assert_eq!(downsample(&big, 3), vec![999_999_999_999; 3]);
        assert_eq!(downsample(&[], 1), Vec::<i64>::new());
    }

    #[test]
    #[should_panic]
    fn downsample_zero_max() { downsample(&[1], 0); }

    #[test]
    #[should_panic]
    fn downsample_negative_point() { downsample(&[1, -1], 5); }

    #[test]
    #[should_panic]
    fn downsample_too_big_point() { downsample(&[1_000_000_000_000], 5); }
}
