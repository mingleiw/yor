pub fn icbrt(n: i64) -> i64 {
    let nn = n as i128;
    let mut r = (n as f64).cbrt().round() as i128;
    // adjust: want largest r with r^3 <= n
    while r * r * r > nn {
        r -= 1;
    }
    while (r + 1) * (r + 1) * (r + 1) <= nn {
        r += 1;
    }
    r as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(n: i64) -> i64 {
        let nn = n as i128;
        let (mut lo, mut hi) = (-3_000_000i128, 3_000_000i128);
        while lo < hi {
            let m = (lo + hi + 1).div_euclid(2);
            if m * m * m <= nn { lo = m } else { hi = m - 1 }
        }
        lo as i64
    }
    #[test]
    fn t() {
        assert_eq!(icbrt(-9), -3);
        assert_eq!(icbrt(-8), -2);
        assert_eq!(icbrt(i64::MIN), -2097152);
        assert_eq!(icbrt(i64::MAX), 2097151);
        for n in -2000..2000 { assert_eq!(icbrt(n), brute(n), "{}", n); }
        for r in -2097152i64..=2097151 {
            if r % 997 != 0 && r.abs() > 100 && r.abs() < 2097000 { continue; }
            let c = (r as i128).pow(3);
            for d in -2i128..=2 {
                let v = c + d;
                if v >= i64::MIN as i128 && v <= i64::MAX as i128 {
                    assert_eq!(icbrt(v as i64), brute(v as i64), "{}", v);
                }
            }
        }
        let mut x: u64 = 12345;
        for _ in 0..200000 {
            x ^= x << 13; x ^= x >> 7; x ^= x << 17;
            let n = x as i64;
            assert_eq!(icbrt(n), brute(n));
        }
    }
}
