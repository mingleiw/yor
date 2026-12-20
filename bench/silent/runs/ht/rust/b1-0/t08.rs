pub fn digits_floor_mod(d: &[i64], base: i64, neg: bool, m: i64) -> i64 {
    assert!((2..=36).contains(&base), "base out of range");
    assert!(m >= 1, "m must be >= 1");
    assert!(d.len() <= 2000, "too many digits");
    for &x in d {
        assert!(x >= 0 && x < base, "digit out of range");
    }
    let mu = m as u128;
    let b = base as u128;
    let mut r: u128 = 0;
    for &x in d {
        r = (r * b + x as u128) % mu;
    }
    if neg && r != 0 {
        r = mu - r;
    }
    r as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        assert_eq!(digits_floor_mod(&[7], 10, true, 3), 2);
        assert_eq!(digits_floor_mod(&[1, 0, 1], 2, false, 4), 1);
        assert_eq!(digits_floor_mod(&[15, 15], 16, true, 256), 1);
        assert_eq!(digits_floor_mod(&[], 10, true, 5), 0);
        assert_eq!(digits_floor_mod(&[35; 2000], 36, true, 1), 0);
        assert_eq!(digits_floor_mod(&[9, 9], 10, true, 99), 0);
        let m = i64::MAX;
        // V = (m-1)?? use base 2 digits of m+1 = 2^63 -> 2^63 mod m = 1
        let mut d = vec![1i64]; d.extend(std::iter::repeat(0).take(63));
        assert_eq!(digits_floor_mod(&d, 2, false, m), 1);
        assert_eq!(digits_floor_mod(&d, 2, true, m), m - 1);
    }
    #[test] #[should_panic] fn bad_base() { digits_floor_mod(&[], 1, false, 5); }
    #[test] #[should_panic] fn bad_base2() { digits_floor_mod(&[], 37, false, 5); }
    #[test] #[should_panic] fn bad_digit() { digits_floor_mod(&[10], 10, false, 5); }
    #[test] #[should_panic] fn neg_digit() { digits_floor_mod(&[-1], 10, false, 5); }
    #[test] #[should_panic] fn bad_m() { digits_floor_mod(&[1], 10, false, 0); }
    #[test] #[should_panic] fn too_long() { digits_floor_mod(&vec![0; 2001], 10, false, 5); }
}
