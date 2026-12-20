pub fn bucket_counts(a: &[i64], origin: i64, width: i64, nb: i64) -> Vec<i64> {
    assert!(a.len() <= 1000, "bucket_counts: len(a) must be <= 1000");
    assert!(width >= 1, "bucket_counts: width must be >= 1");
    assert!((1..=64).contains(&nb), "bucket_counts: nb must be in 1..=64");
    let nbu = nb as usize;
    let mut out = vec![0i64; nbu + 2];
    let w = width as i128;
    for &v in a {
        let d = v as i128 - origin as i128;
        let q = d.div_euclid(w);
        if q < 0 {
            out[0] += 1;
        } else if q >= nb as i128 {
            out[nbu + 1] += 1;
        } else {
            out[q as usize + 1] += 1;
        }
    }
    out
}
