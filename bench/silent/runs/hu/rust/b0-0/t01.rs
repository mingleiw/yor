pub fn parse_hex_literal(s: &[i64], err: i64) -> i64 {
    let n = s.len();
    let mut i = 0usize;
    let mut neg = false;
    if i < n && (s[i] == 43 || s[i] == 45) {
        neg = s[i] == 45;
        i += 1;
    }
    if i + 1 >= n || s[i] != 48 || (s[i + 1] != 120 && s[i + 1] != 88) {
        return err;
    }
    i += 2;
    // need at least one digit
    if i >= n {
        return err;
    }
    let limit: u128 = 1u128 << 63; // max magnitude for negative
    let mut val: u128 = 0;
    let mut over = false;
    let mut prev_digit = false;
    let mut ndig = 0usize;
    while i < n {
        let c = s[i];
        let d: i64 = if (48..=57).contains(&c) {
            c - 48
        } else if (97..=102).contains(&c) {
            c - 97 + 10
        } else if (65..=70).contains(&c) {
            c - 65 + 10
        } else if c == 95 {
            -1
        } else {
            return err;
        };
        if d < 0 {
            // underscore: needs digit before and digit after
            if !prev_digit {
                return err;
            }
            if i + 1 >= n {
                return err;
            }
            prev_digit = false;
        } else {
            prev_digit = true;
            ndig += 1;
            if !over {
                val = val * 16 + d as u128;
                if val > limit {
                    over = true;
                }
            }
        }
        i += 1;
    }
    if ndig == 0 || !prev_digit || over {
        return err;
    }
    if neg {
        if val == limit {
            i64::MIN
        } else {
            -(val as i64)
        }
    } else if val >= limit {
        err
    } else {
        val as i64
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn p(t: &str) -> i64 {
        let v: Vec<i64> = t.bytes().map(|b| b as i64).collect();
        parse_hex_literal(&v, -7)
    }
    #[test]
    fn t() {
        assert_eq!(p("0x0"), 0);
        assert_eq!(p("-0x0"), 0);
        assert_eq!(p("+0x1F"), 31);
        assert_eq!(p("0Xff"), 255);
        assert_eq!(p("0x1_2"), 18);
        assert_eq!(p("0x_12"), -7);
        assert_eq!(p("0x12_"), -7);
        assert_eq!(p("0x1__2"), -7);
        assert_eq!(p("0x"), -7);
        assert_eq!(p(""), -7);
        assert_eq!(p("-"), -7);
        assert_eq!(p("0"), -7);
        assert_eq!(p("x1"), -7);
        assert_eq!(p("+-0x1"), -7);
        assert_eq!(p("0x 1"), -7);
        assert_eq!(p(" 0x1"), -7);
        assert_eq!(p("0x1 "), -7);
        assert_eq!(p("0x1g"), -7);
        assert_eq!(p("0x_"), -7);
        assert_eq!(p("-0x8000000000000000"), i64::MIN);
        assert_eq!(p("0x8000000000000000"), -7);
        assert_eq!(p("-0x8000000000000001"), -7);
        assert_eq!(p("0x7fff_ffff_ffff_ffff"), i64::MAX);
        assert_eq!(p("0x0000000000000000000000000000000000000000000000000000007fffffffffffffff"), i64::MAX);
        assert_eq!(p("0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"), -7);
        assert_eq!(p("-0x00000000000000000000000000000000000000000000008000000000000000"), i64::MIN);
        assert_eq!(p("0x1_2_3"), 0x123);
    }
}
