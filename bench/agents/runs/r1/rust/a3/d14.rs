pub fn trap_water(h: &[i64]) -> i64 {
    let n = h.len();
    if n == 0 {
        return 0;
    }
    let mut left = vec![0i64; n];
    let mut right = vec![0i64; n];
    let mut m = i64::MIN;
    for i in 0..n {
        m = m.max(h[i]);
        left[i] = m;
    }
    m = i64::MIN;
    for i in (0..n).rev() {
        m = m.max(h[i]);
        right[i] = m;
    }
    let mut total: i64 = 0;
    for i in 0..n {
        total += left[i].min(right[i]) - h[i];
    }
    total
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(trap_water(&[]), 0);
        assert_eq!(trap_water(&[5]), 0);
        assert_eq!(trap_water(&[0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]), 6);
        assert_eq!(trap_water(&[4, 2, 0, 3, 2, 5]), 9);
        assert_eq!(trap_water(&[3, 2, 1]), 0);
        let big = 1_000_000_000i64;
        let mut v = vec![0i64; 200];
        v[0] = big;
        v[199] = big;
        assert_eq!(trap_water(&v), 198 * big);
    }
}
