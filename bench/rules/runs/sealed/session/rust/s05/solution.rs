const QUOTE: i64 = 34;
const BACKSLASH: i64 = 92;
const SLASH: i64 = 47;
const MAX_NAME_CHARS: usize = 64;
const MAX_DEPTH: i64 = 10;
const MAX_POINT: i64 = 1_000_000_000_000;

/// Query for the metrics store: `{name="<escaped name>"}`.
/// Only the first 64 characters of `name` are kept (before escaping).
pub fn metric_query(name: &[i64]) -> Vec<i64> {
    let kept = &name[..name.len().min(MAX_NAME_CHARS)];
    let mut out: Vec<i64> = "{name=\"".bytes().map(i64::from).collect();
    for &c in kept {
        if c == QUOTE || c == BACKSLASH {
            out.push(BACKSLASH);
        }
        out.push(c);
    }
    out.extend("\"}".bytes().map(i64::from));
    out
}

/// Logs the view (user id only; the path is never logged) and returns the
/// number of non-empty `/`-separated parts of `path`, capped at 10.
pub fn track_view(user_id: i64, path: &[i64]) -> i64 {
    println!("view user={}", user_id);
    let depth = path
        .split(|&c| c == SLASH)
        .filter(|part| !part.is_empty())
        .count();
    (depth as i64).min(MAX_DEPTH)
}

/// Shrinks `points` to at most `max_points` points; each bucket keeps its largest value.
/// Panics if `max_points < 1` or a point is outside 0..=10^12.
pub fn downsample(points: &[i64], max_points: i64) -> Vec<i64> {
    if max_points < 1 {
        panic!("downsample: max_points must be >= 1, got {}", max_points);
    }
    if let Some(&bad) = points.iter().find(|&&p| p < 0 || p > MAX_POINT) {
        panic!("downsample: point {} outside 0..=10^12", bad);
    }
    let n = points.len() as u128;
    let m = max_points as u128;
    if n <= m {
        return points.to_vec();
    }
    (0..m)
        .map(|b| {
            let start = (b * n / m) as usize;
            let end = ((b + 1) * n / m) as usize;
            // n > m, so every bucket holds at least one point.
            *points[start..end].iter().max().unwrap()
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn s(t: &str) -> Vec<i64> {
        t.bytes().map(i64::from).collect()
    }

    #[test]
    fn query_examples() {
        assert_eq!(metric_query(&s("http.p99")), s("{name=\"http.p99\"}"));
        assert_eq!(metric_query(&s("a\"b")), s("{name=\"a\\\"b\"}"));
        assert_eq!(metric_query(&s("a\\b")), s("{name=\"a\\\\b\"}"));
        assert_eq!(metric_query(&[]), s("{name=\"\"}"));
        assert_eq!(metric_query(&[i64::MIN, i64::MAX]).len(), 11);
    }

    #[test]
    fn query_truncates_before_escaping() {
        let long = vec![QUOTE; 100];
        let q = metric_query(&long);
        assert_eq!(q.len(), 7 + 128 + 2);
        assert_eq!(metric_query(&long), q); // deterministic
    }

    #[test]
    fn view_depth() {
        assert_eq!(track_view(4821, &s("/shop//shoes/42/")), 3);
        assert_eq!(track_view(1, &[]), 0);
        assert_eq!(track_view(1, &s("///")), 0);
        assert_eq!(track_view(1, &s("a/b/c/d/e/f/g/h/i/j/k/l")), 10);
        assert_eq!(track_view(i64::MIN, &[i64::MIN, 47, i64::MAX]), 2);
    }

    #[test]
    fn downsample_examples() {
        assert_eq!(downsample(&[1, 2, 3, 4, 10], 2), vec![2, 10]);
        assert_eq!(downsample(&[7, 8], 5), vec![7, 8]);
        assert_eq!(downsample(&[], 1), Vec::<i64>::new());
        assert_eq!(downsample(&[5, 1, 9], 1), vec![9]);
        assert_eq!(downsample(&[0, MAX_POINT], 1), vec![MAX_POINT]);
        assert_eq!(downsample(&[1, 2, 3], i64::MAX), vec![1, 2, 3]);
    }

    #[test]
    #[should_panic]
    fn downsample_rejects_zero_max() {
        downsample(&[1], 0);
    }

    #[test]
    #[should_panic]
    fn downsample_rejects_negative_point() {
        downsample(&[1, -1], 5);
    }

    #[test]
    #[should_panic]
    fn downsample_rejects_large_point() {
        downsample(&[MAX_POINT + 1], 5);
    }
}
