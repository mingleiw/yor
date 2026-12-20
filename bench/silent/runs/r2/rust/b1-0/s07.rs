pub fn distinct_midpoint(a: &[i64], k: i64) -> i64 {
    let mut d: Vec<i64> = a.to_vec();
    d.sort_unstable();
    d.dedup();
    let k = k as usize;
    let s = d[k] as i128 + d[k + 1] as i128;
    s.div_euclid(2) as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn examples() {
        assert_eq!(distinct_midpoint(&[5, 1, 5, 3], 0), 2);
        assert_eq!(distinct_midpoint(&[5, 1, 5, 3], 1), 4);
        assert_eq!(distinct_midpoint(&[-4, -1], 0), -3);
        assert_eq!(distinct_midpoint(&[i64::MAX, i64::MIN], 0), -1);
        assert_eq!(distinct_midpoint(&[i64::MAX, i64::MAX - 1, 0], 1), i64::MAX - 1);
        assert_eq!(distinct_midpoint(&[i64::MIN, i64::MIN + 1, 0], 0), i64::MIN);
        assert_eq!(distinct_midpoint(&[-3, -3, 0, 0], 0), -2);
    }
}
