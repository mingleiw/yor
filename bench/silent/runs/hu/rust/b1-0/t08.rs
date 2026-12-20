pub fn digits_floor_mod(d: &[i64], base: i64, neg: bool, m: i64) -> i64 {
    if m <= 1 {
        return 0;
    }
    let mm = m as i128;
    let b = base as i128;
    let mut r: i128 = 0;
    for &x in d {
        r = (r * b + x as i128).rem_euclid(mm);
    }
    if neg {
        r = (mm - r).rem_euclid(mm);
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
        assert_eq!(digits_floor_mod(&[0, 0], 10, true, 5), 0);
        assert_eq!(digits_floor_mod(&[9, 9], 10, false, 1), 0);
        let m = i64::MAX;
        let d = vec![35i64; 2000];
        let r = digits_floor_mod(&d, 36, false, m);
        assert!(r >= 0 && r < m);
        let rn = digits_floor_mod(&d, 36, true, m);
        assert_eq!((r as i128 + rn as i128) % m as i128, 0);
        // 2^63 in base 2 mod (2^63-1) = 1
        let mut bits = vec![1i64]; bits.extend(vec![0i64; 63]);
        assert_eq!(digits_floor_mod(&bits, 2, false, m), 1);
        assert_eq!(digits_floor_mod(&bits, 2, true, m), m - 1);
    }
}
