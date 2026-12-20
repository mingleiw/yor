pub fn round_scaled_ratio(num: i64, den: i64, scale: i64) -> i64 {
    let mut n: i128 = (num as i128) * (scale as i128);
    let mut d: i128 = den as i128;
    if d < 0 {
        n = -n;
        d = -d;
    }
    let mut q = n.div_euclid(d);
    let r = n.rem_euclid(d);
    let twice = 2 * r;
    if twice > d || (twice == d && q.rem_euclid(2) == 1) {
        q += 1;
    }
    q as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(round_scaled_ratio(7, 2, 1), 4);
        assert_eq!(round_scaled_ratio(-7, 2, 1), -4);
        assert_eq!(round_scaled_ratio(5, -2, 1), -2);
        assert_eq!(round_scaled_ratio(5, 2, 1), 2);
        assert_eq!(round_scaled_ratio(-5, 2, 1), -2);
        assert_eq!(round_scaled_ratio(1, 2, 1), 0);
        assert_eq!(round_scaled_ratio(-1, 2, 1), 0);
        assert_eq!(round_scaled_ratio(3, 2, 1), 2);
        assert_eq!(round_scaled_ratio(-3, 2, 1), -2);
        assert_eq!(round_scaled_ratio(1, 3, 2), 1);
        assert_eq!(round_scaled_ratio(-1, 3, 2), -1);
        assert_eq!(round_scaled_ratio(i64::MIN, i64::MIN, 5), 5);
        assert_eq!(round_scaled_ratio(i64::MIN, 1, 1), i64::MIN);
        assert_eq!(round_scaled_ratio(i64::MIN, -2, 1), 1i64 << 62);
        assert_eq!(round_scaled_ratio(i64::MAX, i64::MAX, i64::MAX), i64::MAX);
        assert_eq!(round_scaled_ratio(i64::MIN, i64::MAX, i64::MAX), i64::MIN);
        assert_eq!(round_scaled_ratio(i64::MAX, i64::MIN, i64::MAX), i64::MIN + 2);
        // brute small: compare against exact nearest via scanning
        for num in -30i64..=30 {
            for den in -12i64..=12 {
                if den == 0 { continue; }
                for scale in 1i64..=5 {
                    let n = (num * scale) as i128;
                    let dd = den as i128;
                    // find k minimizing |n/dd - k| i.e. |n - k*dd| / |dd|
                    let mut best: Option<i128> = None;
                    for k in -200i128..=200 {
                        let e = (n - k * dd).abs();
                        match best {
                            None => best = Some(k),
                            Some(b) => {
                                let eb = (n - b * dd).abs();
                                if e < eb || (e == eb && k % 2 == 0) { best = Some(k); }
                            }
                        }
                    }
                    assert_eq!(round_scaled_ratio(num, den, scale) as i128, best.unwrap(), "{} {} {}", num, den, scale);
                }
            }
        }
    }
}
