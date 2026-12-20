fn hex_value(c: i64) -> Option<u128> {
    match c {
        48..=57 => Some((c - 48) as u128),
        97..=102 => Some((c - 97 + 10) as u128),
        65..=70 => Some((c - 65 + 10) as u128),
        _ => None,
    }
}

pub fn parse_hex_literal(s: &[i64], err: i64) -> i64 {
    assert!(s.len() <= 80, "parse_hex_literal: len(s) > 80");
    assert!((-1000..=-1).contains(&err), "parse_hex_literal: err not in -1000..-1");
    for &c in s {
        assert!((32..=126).contains(&c), "parse_hex_literal: element not printable ASCII");
    }
    let n = s.len();
    let mut i = 0usize;
    let mut neg = false;
    if i < n && (s[i] == 43 || s[i] == 45) {
        neg = s[i] == 45;
        i += 1;
    }
    if !(i < n && s[i] == 48) {
        return err;
    }
    i += 1;
    if !(i < n && (s[i] == 120 || s[i] == 88)) {
        return err;
    }
    i += 1;
    const CAP: u128 = 1u128 << 64;
    let mut v: u128 = 0;
    let mut digits = 0usize;
    let mut prev_digit = false;
    while i < n {
        let c = s[i];
        if c == 95 {
            if !prev_digit {
                return err;
            }
            prev_digit = false;
        } else if let Some(dv) = hex_value(c) {
            v = v * 16 + dv;
            if v > CAP {
                v = CAP;
            }
            digits += 1;
            prev_digit = true;
        } else {
            return err;
        }
        i += 1;
    }
    if digits == 0 || !prev_digit {
        return err;
    }
    if neg {
        let x = -(v as i128);
        if x >= i64::MIN as i128 {
            return x as i64;
        }
        err
    } else if v <= i64::MAX as u128 {
        v as i64
    } else {
        err
    }
}
