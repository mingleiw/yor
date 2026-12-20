pub fn max_window(a: &[i64], k: i64) -> Vec<i64> {
    let n = a.len();
    let k_us = k as usize;
    if k < 1 || k_us > n {
        return vec![0, 0, 0];
    }
    let mut s: i128 = 0;
    for &x in &a[..k_us] {
        s += x as i128;
    }
    let mut best = s;
    let mut start = 0usize;
    for i in 1..=(n - k_us) {
        s += a[i + k_us - 1] as i128 - a[i - 1] as i128;
        if s > best {
            best = s;
            start = i;
        }
    }
    let mean = best.div_euclid(k as i128);
    vec![best as i64, start as i64, mean as i64]
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(max_window(&[i64::MAX, -i64::MAX, i64::MAX], 2), vec![0, 0, 0]);
        assert_eq!(max_window(&[-3, -4], 2), vec![-7, 0, -4]);
        assert_eq!(max_window(&[1, 2, 3, 0, 6], 2), vec![6, 3, 3]);
        assert_eq!(max_window(&[5, 0, 5], 1), vec![5, 0, 5]);
        assert_eq!(max_window(&[i64::MIN], 1), vec![i64::MIN, 0, i64::MIN]);
        assert_eq!(max_window(&[i64::MIN, i64::MAX, i64::MIN], 2), vec![-1, 0, -1]);
        assert_eq!(max_window(&[i64::MAX, i64::MIN, i64::MAX], 2), vec![-1, 0, -1]);
    }
}
