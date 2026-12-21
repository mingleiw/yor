/// Query for the metrics store: `{name="` + escaped name + `"}`.
/// Every `"` (34) and `\` (92) in the name gets a `\` written before it.
pub fn metric_query(name: &[i64]) -> Vec<i64> {
    let mut out: Vec<i64> = Vec::with_capacity(name.len() * 2 + 9);
    for &c in "{name=\"".as_bytes() {
        out.push(c as i64);
    }
    for &c in name {
        if c == 34 || c == 92 {
            out.push(92);
        }
        out.push(c);
    }
    out.push(34); // "
    out.push(125); // }
    out
}

/// Logs one `view` line with the user id (the path is not logged, since it may hold
/// arbitrary text), and returns the number of non-empty `/`-separated parts of `path`.
pub fn track_view(user_id: i64, path: &[i64]) -> i64 {
    println!("view user={}", user_id);
    let mut depth: i64 = 0;
    let mut in_part = false;
    for &c in path {
        if c == 47 {
            in_part = false;
        } else if !in_part {
            in_part = true;
            depth += 1;
        }
    }
    depth
}

/// Shrinks a series to at most `max_points` points by bucket averages (rounded down).
/// Panics on an invalid call (`max_points < 1` when shrinking is needed).
pub fn downsample(points: &[i64], max_points: i64) -> Vec<i64> {
    let n = points.len() as i128;
    if n <= max_points as i128 {
        return points.to_vec();
    }
    if max_points < 1 {
        panic!("downsample: max_points must be >= 1, got {}", max_points);
    }
    let m = max_points as i128;
    let mut out = Vec::with_capacity(max_points as usize);
    for b in 0..m {
        let lo = (b * n / m) as usize;
        let hi = ((b + 1) * n / m) as usize;
        // n > m guarantees hi - lo >= 1.
        let sum: i128 = points[lo..hi].iter().map(|&x| x as i128).sum();
        let cnt = (hi - lo) as i128;
        out.push(sum.div_euclid(cnt) as i64);
    }
    out
}
