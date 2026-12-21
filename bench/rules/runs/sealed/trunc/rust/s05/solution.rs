use std::io::Write;

const QUOTE: i64 = 34;
const BACKSLASH: i64 = 92;
const SLASH: i64 = 47;
const MAX_POINT: i64 = 1_000_000_000_000;

fn text(s: &str) -> Vec<i64> {
    s.bytes().map(|b| b as i64).collect()
}

/// Builds `{name="..."}`, escaping every `"` and `\` that comes from `name`.
pub fn metric_query(name: &[i64]) -> Vec<i64> {
    let mut out = text("{name=\"");
    out.reserve(name.len() + 2);
    for &c in name {
        if c == QUOTE || c == BACKSLASH {
            out.push(BACKSLASH);
        }
        out.push(c);
    }
    out.extend(text("\"}"));
    out
}

/// Logs the view (user id only) and returns the number of non-empty `/`-separated parts of `path`.
pub fn track_view(user_id: i64, path: &[i64]) -> i64 {
    // Write errors (e.g. closed stdout) are ignored so this never panics; the path is not logged.
    let _ = writeln!(std::io::stdout(), "view user={}", user_id);
    path.split(|&c| c == SLASH).filter(|part| !part.is_empty()).count() as i64
}

/// Shrinks `points` to at most `max_points` by averaging buckets (rounded down).
/// Panics on `max_points < 1` or a point outside 0..=10^12.
pub fn downsample(points: &[i64], max_points: i64) -> Vec<i64> {
    if max_points < 1 {
        panic!("downsample: max_points must be >= 1, got {}", max_points);
    }
    if let Some(bad) = points.iter().find(|&&p| p < 0 || p > MAX_POINT) {
        panic!("downsample: point {} outside 0..10^12", bad);
    }
    let n = points.len() as u128;
    let m = max_points as u128;
    if n <= m {
        return points.to_vec();
    }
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

    fn s(v: &[i64]) -> String {
        v.iter().map(|&c| c as u8 as char).collect()
    }

    #[test]
    fn query_examples() {
        assert_eq!(s(&metric_query(&text("http.p99"))), "{name=\"http.p99\"}");
        assert_eq!(s(&metric_query(&text("a\"b"))), "{name=\"a\\\"b\"}");
        assert_eq!(s(&metric_query(&text("a\\b"))), "{name=\"a\\\\b\"}");
        assert_eq!(s(&metric_query(&[])), "{name=\"\"}");
        let odd = metric_query(&[i64::MIN, i64::MAX, -1]);
        assert_eq!(&odd[7..10], &[i64::MIN, i64::MAX, -1]);
    }

    #[test]
    fn view_examples() {
        assert_eq!(track_view(4821, &text("/shop//shoes/42/")), 3);
        assert_eq!(track_view(i64::MIN, &[]), 0);
        assert_eq!(track_view(-1, &text("///")), 0);
        assert_eq!(track_view(0, &[i64::MAX, 47, i64::MIN]), 2);
    }

    #[test]
    fn downsample_examples() {
        assert_eq!(downsample(&[1, 2, 3, 4, 10], 2), vec![1, 5]);
        assert_eq!(downsample(&[7, 8], 5), vec![7, 8]);
        assert_eq!(downsample(&[], 1), Vec::<i64>::new());
        assert_eq!(downsample(&[MAX_POINT, MAX_POINT, MAX_POINT], 1), vec![MAX_POINT]);
        assert_eq!(downsample(&[1, 2, 3], i64::MAX), vec![1, 2, 3]);
        assert_eq!(downsample(&[0, 3, 6, 9, 12, 15, 18], 3), vec![1, 7, 15]);
    }

    #[test]
    #[should_panic]
    fn downsample_zero_max() {
        downsample(&[1, 2], 0);
    }

    #[test]
    #[should_panic]
    fn downsample_negative_max_small_input() {
        downsample(&[], -5);
    }

    #[test]
    #[should_panic]
    fn downsample_negative_point() {
        downsample(&[1, -1], 5);
    }

    #[test]
    #[should_panic]
    fn downsample_too_big_point() {
        downsample(&[MAX_POINT + 1], 5);
    }
}
