pub fn lower_bound(a: &[i64], x: i64) -> i64 {
    let (mut lo, mut hi) = (0usize, a.len());
    while lo < hi {
        let mid = lo + (hi - lo) / 2;
        if a[mid] < x {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    lo as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(lower_bound(&[], 5), 0);
        assert_eq!(lower_bound(&[1], 0), 0);
        assert_eq!(lower_bound(&[1], 1), 0);
        assert_eq!(lower_bound(&[1], 2), 1);
        assert_eq!(lower_bound(&[1, 2, 2, 2, 3], 2), 1);
        assert_eq!(lower_bound(&[1, 2, 2, 2, 3], 3), 4);
        assert_eq!(lower_bound(&[1, 2, 2, 2, 3], 4), 5);
        // brute force
        let a = [-5, -5, -2, 0, 0, 0, 3, 7, 7, 10];
        for x in -7..12 {
            let exp = a.iter().position(|&v| v >= x).unwrap_or(a.len()) as i64;
            assert_eq!(lower_bound(&a, x), exp);
        }
    }
}
