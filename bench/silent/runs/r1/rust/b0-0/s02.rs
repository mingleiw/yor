pub fn count_in_range(a: &[i64], lo: i64, hi: i64) -> i64 {
    assert!(a.len() <= 1000, "count_in_range: len(a) must be <= 1000");
    assert!(lo <= hi, "count_in_range: lo must be <= hi");
    for w in a.windows(2) {
        assert!(w[0] <= w[1], "count_in_range: a must be sorted nondecreasing");
    }
    let mut n: i64 = 0;
    for &v in a {
        if lo <= v && v <= hi {
            n += 1;
        }
    }
    n
}
