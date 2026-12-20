pub fn distinct_midpoint(a: &[i64], k: i64) -> i64 {
    assert!(a.len() <= 2000, "len(a) must be <= 2000");
    assert!(k >= 0, "k must be >= 0");
    let mut d: Vec<i64> = a.to_vec();
    d.sort_unstable();
    d.dedup();
    assert!((k as i128) + 2 <= d.len() as i128, "k + 2 must be <= number of distinct values");
    let ku = k as usize;
    let s = d[ku] as i128 + d[ku + 1] as i128;
    s.div_euclid(2) as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    const MN: i64 = i64::MIN;
    const MX: i64 = i64::MAX;
    #[test]
    fn basic() {
        assert_eq!(distinct_midpoint(&[5, 1, 5, 3], 0), 2);
        assert_eq!(distinct_midpoint(&[5, 1, 5, 3], 1), 4);
        assert_eq!(distinct_midpoint(&[-4, -1], 0), -3);
        assert_eq!(distinct_midpoint(&[MX, MN], 0), -1);
        assert_eq!(distinct_midpoint(&[MX, MX - 1], 0), MX - 1);
        assert_eq!(distinct_midpoint(&[MN, MN + 1, MN], 0), MN);
    }
    #[test] #[should_panic] fn kneg() { distinct_midpoint(&[1, 2], -1); }
    #[test] #[should_panic] fn ktoo() { distinct_midpoint(&[1, 2, 2], 1); }
    #[test] #[should_panic] fn kmax() { distinct_midpoint(&[1, 2, 3], MX); }
    #[test] #[should_panic] fn empty() { distinct_midpoint(&[], 0); }
    #[test] #[should_panic] fn big() { let v: Vec<i64> = (0..2001).collect(); distinct_midpoint(&v, 0); }
}
