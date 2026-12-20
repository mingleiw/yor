pub fn percentile_permille(xs: &[i64], q: i64) -> i64 {
    let n = xs.len();
    assert!((1..=10000).contains(&n), "len out of range");
    assert!((0..=1000).contains(&q), "q out of range");
    let mut s = xs.to_vec();
    s.sort_unstable();
    let num = q as i128 * (n as i128 - 1);
    let i = (num / 1000) as usize;
    let r = num % 1000;
    if r == 0 {
        return s[i];
    }
    let lo = s[i] as i128;
    let diff = s[i + 1] as i128 - lo; // >= 0
    let v = lo + (diff * r).div_euclid(1000);
    assert!(v >= i64::MIN as i128 && v <= i64::MAX as i128);
    v as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        assert_eq!(percentile_permille(&[10, 20], 500), 15);
        assert_eq!(percentile_permille(&[3, 1, 2], 250), 1);
        assert_eq!(percentile_permille(&[-3, -2], 500), -3);
        assert_eq!(percentile_permille(&[4], 0), 4);
        assert_eq!(percentile_permille(&[4], 1000), 4);
        assert_eq!(percentile_permille(&[i64::MIN, i64::MAX], 500), -1);
        assert_eq!(percentile_permille(&[i64::MIN, i64::MAX], 1000), i64::MAX);
        assert_eq!(percentile_permille(&[i64::MIN, i64::MAX], 0), i64::MIN);
        assert_eq!(percentile_permille(&[i64::MIN, i64::MAX], 999), i64::MAX - 18446744073709551 - 1 + 1 - 0 + (i64::MIN as i128 + (u64::MAX as i128 * 999) / 1000 - (i64::MAX as i128 - 18446744073709551)) as i64);
    }
    #[test] #[should_panic] fn empty() { percentile_permille(&[], 500); }
    #[test] #[should_panic] fn bad_q() { percentile_permille(&[1], 1001); }
    #[test] #[should_panic] fn neg_q() { percentile_permille(&[1], -1); }
}
