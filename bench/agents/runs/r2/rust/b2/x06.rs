pub fn isqrt(n: i64) -> i64 {
    if n <= 0 {
        return 0;
    }
    let n128 = n as i128;
    let mut r = (n as f64).sqrt() as i128;
    while r * r > n128 {
        r -= 1;
    }
    while (r + 1) * (r + 1) <= n128 {
        r += 1;
    }
    r as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(isqrt(0), 0);
        assert_eq!(isqrt(1), 1);
        assert_eq!(isqrt(2), 1);
        assert_eq!(isqrt(3), 1);
        assert_eq!(isqrt(4), 2);
        assert_eq!(isqrt(i64::MAX), 3037000499);
        for r in [3037000499i64, 3037000498, 1_000_000_000, 99999999, 2147483648] {
            assert_eq!(isqrt(r * r), r);
            assert_eq!(isqrt(r * r - 1), r - 1);
            if r < 3037000499 { assert_eq!(isqrt(r * r + 2 * r), r); }
        }
        for n in 0..100000i64 {
            let r = isqrt(n);
            assert!(r * r <= n && (r + 1) * (r + 1) > n);
        }
    }
}
