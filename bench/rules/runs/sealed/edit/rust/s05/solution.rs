pub fn metric_query(name: &[i64]) -> Vec<i64> {
    let mut out: Vec<i64> = vec![123, 110, 97, 109, 101, 61, 34]; // {name="
    for &c in name {
        // Metric names are case-insensitive: lowercase ASCII A-Z only.
        let c = if (65..=90).contains(&c) { c + 32 } else { c };
        if c == 34 || c == 92 {
            out.push(92);
        }
        out.push(c);
    }
    out.push(34);
    out.push(125); // "}
    out
}

pub fn track_view(user_id: i64, path: &[i64]) -> i64 {
    let mut depth = 0;
    let mut prev_sep = true;
    for &c in path {
        if c == 47 {
            prev_sep = true;
        } else {
            if prev_sep {
                depth += 1;
            }
            prev_sep = false;
        }
    }
    println!("view user={}", user_id);
    depth
}

pub fn downsample(points: &[i64], max_points: i64) -> Vec<i64> {
    assert!(max_points >= 1, "max_points must be at least 1");
    assert!(points.iter().all(|&p| (0..=1_000_000_000_000).contains(&p)), "a point is outside 0..10^12");
    let n = points.len();
    if (n as i64) <= max_points {
        return points.to_vec();
    }
    let m = max_points as usize;
    let mut out = Vec::with_capacity(m);
    for b in 0..m {
        let (lo, hi) = (b * n / m, (b + 1) * n / m);
        let s: i64 = points[lo..hi].iter().sum();
        out.push(s / (hi - lo) as i64);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn t(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn metric_query_lowercases_and_escapes() {
        assert_eq!(metric_query(&t("http.p99")), t("{name=\"http.p99\"}"));
        assert_eq!(metric_query(&t("API.Latency")), t("{name=\"api.latency\"}"));
        assert_eq!(metric_query(&t("A\"B\\")), t("{name=\"a\\\"b\\\\\"}"));
        assert_eq!(metric_query(&[i64::MIN, i64::MAX, 64, 91]), {
            let mut v = t("{name=\"");
            v.extend([i64::MIN, i64::MAX, 64, 91]);
            v.extend(t("\"}"));
            v
        });
    }

    #[test]
    fn track_view_depth() {
        assert_eq!(track_view(4821, &t("/shop//shoes/42/")), 3);
        assert_eq!(track_view(i64::MIN, &[]), 0);
        assert_eq!(track_view(1, &[i64::MAX, 47, i64::MIN]), 2);
    }

    #[test]
    fn downsample_examples() {
        assert_eq!(downsample(&[1, 2, 3, 4, 10], 2), vec![1, 5]);
        assert_eq!(downsample(&[7, 8], 5), vec![7, 8]);
    }

    #[test]
    #[should_panic]
    fn downsample_rejects_zero() {
        downsample(&[1], 0);
    }

    #[test]
    #[should_panic]
    fn downsample_rejects_negative_point() {
        downsample(&[-1], 3);
    }
}
