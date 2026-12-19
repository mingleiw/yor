pub fn rotate_right(a: &[i64], k: i64) -> Vec<i64> {
    let n = a.len();
    if n == 0 {
        return Vec::new();
    }
    let s = k.rem_euclid(n as i64) as usize;
    let mut out = vec![0i64; n];
    for i in 0..n {
        out[(i + s) % n] = a[i];
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(rotate_right(&[], 5), Vec::<i64>::new());
        assert_eq!(rotate_right(&[1, 2, 3], 1), vec![3, 1, 2]);
        assert_eq!(rotate_right(&[1, 2, 3], -1), vec![2, 3, 1]);
        assert_eq!(rotate_right(&[1, 2, 3], 3), vec![1, 2, 3]);
        assert_eq!(rotate_right(&[1, 2, 3], 1_000_000_000_000), vec![3, 1, 2]);
        assert_eq!(rotate_right(&[1, 2, 3], -1_000_000_000_000), vec![2, 3, 1]);
        assert_eq!(rotate_right(&[7], -4), vec![7]);
    }
}
