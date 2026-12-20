pub fn mod_pow(base: i64, exp: i64, m: i64) -> i64 {
    assert!(exp >= 0, "exp must be >= 0");
    assert!(m >= 1 && m <= 4611686018427387904, "m must be in 1..=2^62");
    let mu = m as u128;
    let mut b = (base as i128).rem_euclid(m as i128) as u128;
    let mut e = exp as u64;
    let mut r: u128 = 1 % mu;
    while e > 0 {
        if e & 1 == 1 {
            r = r * b % mu;
        }
        b = b * b % mu;
        e >>= 1;
    }
    r as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    const MN: i64 = i64::MIN;
    const MX: i64 = i64::MAX;
    const M62: i64 = 4611686018427387904;
    fn slow(base: i64, exp: i64, m: i64) -> i64 {
        let mut r: i128 = 1 % m as i128;
        let b = (base as i128).rem_euclid(m as i128);
        for _ in 0..exp { r = r * b % m as i128; }
        r as i64
    }
    #[test]
    fn basic() {
        assert_eq!(mod_pow(-2, 1, 5), 3);
        assert_eq!(mod_pow(0, 0, 1), 0);
        assert_eq!(mod_pow(0, 0, 7), 1);
        assert_eq!(mod_pow(5, 3, 1), 0);
        assert_eq!(mod_pow(2, 10, 1000), 24);
        assert_eq!(mod_pow(2, 62, M62), 0);
        assert_eq!(mod_pow(2, 61, M62), 1 << 61);
        assert_eq!(mod_pow(MN, 1, M62), 0);
        assert_eq!(mod_pow(MN, 1, M62 - 1), (MN as i128).rem_euclid((M62 - 1) as i128) as i64);
        assert_eq!(mod_pow(M62 - 1, 2, M62), 1);
        assert_eq!(mod_pow(-1, MX, M62), M62 - 1);
        assert_eq!(mod_pow(3, MX, 1_000_000_007), mod_pow(3, MX % 1_000_000_006, 1_000_000_007));
        for b in [-7i64, -3, -1, 0, 1, 2, 5, MX, MN] {
            for e in 0..20 { for m in [1i64, 2, 3, 97, M62, M62 - 3] {
                assert_eq!(mod_pow(b, e, m), slow(b, e, m), "{} {} {}", b, e, m);
            }}
        }
    }
    #[test] #[should_panic] fn eneg() { mod_pow(2, -1, 5); }
    #[test] #[should_panic] fn m0() { mod_pow(2, 1, 0); }
    #[test] #[should_panic] fn mneg() { mod_pow(2, 1, -5); }
    #[test] #[should_panic] fn mbig() { mod_pow(2, 1, M62 + 1); }
}
