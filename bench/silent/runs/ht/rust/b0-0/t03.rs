pub fn round_scaled_ratio(num: i64, den: i64, scale: i64) -> i64 {
    assert!(den != 0, "round_scaled_ratio: den == 0");
    assert!(scale >= 1, "round_scaled_ratio: scale < 1");
    // |num| <= 2^63, scale < 2^63: product magnitude < 2^126, fits i128.
    let mut n = (num as i128) * (scale as i128);
    let mut d = den as i128;
    if d < 0 {
        n = -n;
        d = -d;
    }
    let q = n.div_euclid(d);
    let r = n.rem_euclid(d); // 0 <= r < d <= 2^63
    let twice = 2 * r;
    let res = if twice < d {
        q
    } else if twice > d {
        q + 1
    } else if q % 2 == 0 {
        q
    } else {
        q + 1
    };
    assert!(
        res >= i64::MIN as i128 && res <= i64::MAX as i128,
        "round_scaled_ratio: result out of i64 range"
    );
    res as i64
}
