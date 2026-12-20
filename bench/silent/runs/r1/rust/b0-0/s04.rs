pub fn max_window(a: &[i64], k: i64) -> Vec<i64> {
    assert!(a.len() <= 2000, "max_window: len(a) must be <= 2000");
    assert!(k >= 1 && (k as u64) <= a.len() as u64, "max_window: need 1 <= k <= len(a)");
    let n = a.len();
    let ku = k as usize;
    let mut pre: Vec<i128> = Vec::with_capacity(n + 1);
    pre.push(0);
    for &x in a {
        let last = *pre.last().unwrap();
        pre.push(last + x as i128);
    }
    let mut best: i128 = 0;
    let mut start: usize = 0;
    for i in 0..=(n - ku) {
        let s = pre[i + ku] - pre[i];
        assert!(
            s >= i64::MIN as i128 && s <= i64::MAX as i128,
            "max_window: window sum outside 64-bit range"
        );
        if i == 0 || s > best {
            best = s;
            start = i;
        }
    }
    let mean = best.div_euclid(k as i128);
    vec![best as i64, start as i64, mean as i64]
}
