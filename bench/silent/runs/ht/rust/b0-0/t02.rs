pub fn count_close_pairs(a: &[i64], d: i64) -> i64 {
    assert!(a.len() <= 5000, "count_close_pairs: len(a) > 5000");
    assert!(d >= 0, "count_close_pairs: d < 0");
    for w in a.windows(2) {
        assert!(w[0] <= w[1], "count_close_pairs: a not non-decreasing");
    }
    let d = d as i128;
    let mut count: i64 = 0;
    let mut i = 0usize;
    for j in 0..a.len() {
        while (a[j] as i128) - (a[i] as i128) > d {
            i += 1;
        }
        count += (j - i) as i64;
    }
    count
}
