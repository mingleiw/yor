fn gcd_u64(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        let t = a % b;
        a = b;
        b = t;
    }
    a
}

pub fn gcd_all(a: &[i64]) -> i64 {
    let mut g: u64 = 0;
    for &x in a {
        g = gcd_u64(g, x.unsigned_abs());
    }
    // g <= max |x| <= 2^63 - 1 for allowed inputs; guard anyway.
    if g > i64::MAX as u64 {
        i64::MAX
    } else {
        g as i64
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(gcd_all(&[]), 0);
        assert_eq!(gcd_all(&[0]), 0);
        assert_eq!(gcd_all(&[0, 0]), 0);
        assert_eq!(gcd_all(&[-6]), 6);
        assert_eq!(gcd_all(&[0, -9]), 9);
        assert_eq!(gcd_all(&[12, -18, 30]), 6);
        assert_eq!(gcd_all(&[i64::MAX]), i64::MAX);
        assert_eq!(gcd_all(&[-i64::MAX, i64::MAX]), i64::MAX);
        assert_eq!(gcd_all(&[-i64::MAX, 0]), i64::MAX);
        assert_eq!(gcd_all(&[7, 13]), 1);
    }
}
