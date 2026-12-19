pub fn parse_int(s: &[i64]) -> i64 {
    let mut i = 0usize;
    let n = s.len();
    while i < n && s[i] == 32 {
        i += 1;
    }
    let mut neg = false;
    if i < n && (s[i] == 43 || s[i] == 45) {
        neg = s[i] == 45;
        i += 1;
    }
    // Accumulate magnitude, capped just above the largest needed value.
    const CAP: i64 = 2_147_483_648;
    let mut val: i64 = 0;
    let mut any = false;
    while i < n && s[i] >= 48 && s[i] <= 57 {
        any = true;
        val = val * 10 + (s[i] - 48);
        if val > CAP {
            val = CAP + 1;
        }
        i += 1;
    }
    if !any {
        return 0;
    }
    let signed = if neg { -val } else { val };
    signed.clamp(-2_147_483_648, 2_147_483_647)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn p(s: &str) -> i64 {
        let v: Vec<i64> = s.bytes().map(|b| b as i64).collect();
        parse_int(&v)
    }
    #[test]
    fn t() {
        assert_eq!(p(""), 0);
        assert_eq!(p("   "), 0);
        assert_eq!(p("42"), 42);
        assert_eq!(p("   -42abc"), -42);
        assert_eq!(p("+-1"), 0);
        assert_eq!(p("-+1"), 0);
        assert_eq!(p("+"), 0);
        assert_eq!(p("-0"), 0);
        assert_eq!(p("2147483647"), 2147483647);
        assert_eq!(p("2147483648"), 2147483647);
        assert_eq!(p("-2147483648"), -2147483648);
        assert_eq!(p("-2147483649"), -2147483648);
        assert_eq!(p(&"9".repeat(60)), 2147483647);
        assert_eq!(p(&format!("-{}", "9".repeat(59))), -2147483648);
        assert_eq!(p(&format!("{}1", "0".repeat(58))), 1);
        assert_eq!(p("\t1"), 0);
        assert_eq!(p(" 12 34"), 12);
        assert_eq!(parse_int(&[32, 0, 49]), 0);
    }
}
