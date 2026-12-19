pub fn icbrt(n: i64) -> i64 {
    let n = n as i128;
    // initial estimate via f64, then adjust
    let mut r = (n as f64).cbrt().round() as i128;
    while r * r * r > n {
        r -= 1;
    }
    while (r + 1) * (r + 1) * (r + 1) <= n {
        r += 1;
    }
    r as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(n: i64) -> i64 {
        let n = n as i128;
        let (mut lo, mut hi) = (-3_000_000i128, 3_000_000i128);
        while lo < hi {
            let m = lo + (hi - lo + 1) / 2;
            if m * m * m <= n { lo = m } else { hi = m - 1 }
        }
        lo as i64
    }
    #[test]
    fn t() {
        assert_eq!(icbrt(-9), -3);
        assert_eq!(icbrt(-8), -2);
        assert_eq!(icbrt(0), 0);
        assert_eq!(icbrt(-1), -1);
        assert_eq!(icbrt(i64::MIN), -2097152);
        assert_eq!(icbrt(i64::MAX), 2097151);
        let mut v = vec![i64::MIN, i64::MAX, i64::MIN + 1, i64::MAX - 1];
        for r in -2097153i64..=2097153 {
            if r % 97 == 0 || r.abs() < 1000 || r.abs() > 2097100 {
                let c = (r as i128).pow(3);
                for d in -2i128..=2 {
                    let x = c + d;
                    if x >= i64::MIN as i128 && x <= i64::MAX as i128 { v.push(x as i64); }
                }
            }
        }
        for x in -5000..5000 { v.push(x); }
        for x in v { assert_eq!(icbrt(x), brute(x), "{}", x); }
    }
}
