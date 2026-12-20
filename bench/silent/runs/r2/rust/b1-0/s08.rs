pub fn mod_pow(base: i64, exp: i64, m: i64) -> i64 {
    if m <= 1 {
        return 0;
    }
    let m = m as u128;
    let mut b = (base as i128).rem_euclid(m as i128) as u128;
    let mut e = exp as u64;
    let mut r: u128 = 1 % m;
    while e > 0 {
        if e & 1 == 1 {
            r = r * b % m;
        }
        b = b * b % m;
        e >>= 1;
    }
    r as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn slow(base: i64, exp: i64, m: i64) -> i64 {
        let mut r: i128 = 1 % m as i128;
        for _ in 0..exp {
            r = (r * base as i128).rem_euclid(m as i128);
        }
        r as i64
    }
    #[test]
    fn examples() {
        assert_eq!(mod_pow(-2, 1, 5), 3);
        assert_eq!(mod_pow(0, 0, 7), 1);
        assert_eq!(mod_pow(0, 0, 1), 0);
        assert_eq!(mod_pow(5, 100, 1), 0);
        assert_eq!(mod_pow(-2, 3, 5), 2);
        let m = 1i64 << 62;
        assert_eq!(mod_pow(i64::MIN, 1, m), 0);
        assert_eq!(mod_pow(m - 1, 2, m), 1);
        assert_eq!(mod_pow(m - 1, i64::MAX, m), m - 1);
        assert_eq!(mod_pow(2, 61, m), 1 << 61);
        assert_eq!(mod_pow(2, 62, m), 0);
        assert_eq!(mod_pow(i64::MIN + 1, 3, 1000000007), slow(i64::MIN + 1, 3, 1000000007));
        let p = 4611686018427387847i64; // arbitrary large odd
        assert_eq!(mod_pow(3, 5, p), 243);
        for b in -20..20 {
            for e in 0..15 {
                for mm in 1..30 {
                    assert_eq!(mod_pow(b, e, mm), slow(b, e, mm), "{} {} {}", b, e, mm);
                }
            }
        }
        // Fermat check with prime 2^61-1
        let p = (1i64 << 61) - 1;
        assert_eq!(mod_pow(123456789, p - 1, p), 1);
        assert_eq!(mod_pow(-123456789, p - 1, p), 1);
    }
}
