pub fn bucket_counts(a: &[i64], origin: i64, width: i64, nb: i64) -> Vec<i64> {
    let nbu = if nb < 0 { 0 } else { nb as usize };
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

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(bucket_counts(&[], 0, 1, 2), vec![0, 0, 0, 0]);
        assert_eq!(bucket_counts(&[-1, 0, 1, 2, 3, 4], 0, 2, 2), vec![1, 2, 2, 1]);
        assert_eq!(bucket_counts(&[i64::MIN, i64::MAX], i64::MAX, 1, 1), vec![1, 1, 0]);
        assert_eq!(bucket_counts(&[i64::MAX], i64::MIN, i64::MAX, 2), vec![0, 0, 0, 1]);
        assert_eq!(bucket_counts(&[i64::MAX - 2], i64::MIN, i64::MAX, 2), vec![0, 0, 1, 0]);
        assert_eq!(bucket_counts(&[4], 5, 3, 1), vec![1, 0, 0]);
    }
}
