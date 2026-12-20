pub fn percentile_permille(xs: &[i64], q: i64) -> i64 {
    let mut s = xs.to_vec();
    s.sort_unstable();
    let n = s.len() as i128;
    let num = q as i128 * (n - 1);
    let i = num.div_euclid(1000);
    let r = num.rem_euclid(1000);
    let iu = i as usize;
    if r == 0 || iu + 1 >= s.len() {
        return s[iu.min(s.len() - 1)];
    }
    let lo = s[iu] as i128;
    let hi = s[iu + 1] as i128;
    let add = ((hi - lo) * r).div_euclid(1000);
    (lo + add) as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn exp_small() -> i64 {
        // n=3, q=1: pos = 2/1000, between MIN and 0: MIN + floor(2^63 * 2 / 1000)
        (i64::MIN as i128 + ((1i128 << 63) * 2).div_euclid(1000)) as i64
    }
    #[test]
    fn basic() {
        assert_eq!(percentile_permille(&[10, 20], 500), 15);
        assert_eq!(percentile_permille(&[3, 1, 2], 250), 1);
        assert_eq!(percentile_permille(&[-3, -2], 500), -3);
        assert_eq!(percentile_permille(&[4], 0), 4);
        assert_eq!(percentile_permille(&[4], 1000), 4);
        assert_eq!(percentile_permille(&[1, 2, 3], 1000), 3);
        assert_eq!(percentile_permille(&[1, 2, 3], 0), 1);
        assert_eq!(percentile_permille(&[i64::MIN, i64::MAX], 500), -1);
        let exp = (i64::MIN as i128 + (((1i128 << 64) - 1) * 999).div_euclid(1000)) as i64;
        assert_eq!(percentile_permille(&[i64::MIN, i64::MAX], 999), exp);
        assert_eq!(percentile_permille(&[i64::MAX, i64::MIN, 0], 1), exp_small());
        assert_eq!(percentile_permille(&[5, 5, 5, 5], 333), 5);
        assert_eq!(percentile_permille(&[0, 1], 1), 0);
        assert_eq!(percentile_permille(&[-1, 0], 1), -1);
    }
}
