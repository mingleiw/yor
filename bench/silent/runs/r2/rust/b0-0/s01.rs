pub fn parse_bounded(text: &[i64]) -> i64 {
    const MALFORMED: i64 = i64::MIN;
    const OUT: i64 = i64::MAX;
    let n = text.len();
    if n == 0 {
        return MALFORMED;
    }
    let mut i = 0usize;
    let mut neg = false;
    if text[0] == 43 || text[0] == 45 {
        neg = text[0] == 45;
        i = 1;
    }
    if i >= n {
        return MALFORMED;
    }
    for &c in &text[i..] {
        if !(48..=57).contains(&c) {
            return MALFORMED;
        }
    }
    // skip leading zeros
    while i < n && text[i] == 48 {
        i += 1;
    }
    let sig = n - i;
    if sig > 19 {
        return OUT;
    }
    let mut v: i128 = 0;
    for &c in &text[i..] {
        v = v * 10 + (c - 48) as i128;
    }
    if neg {
        v = -v;
    }
    let lim: i128 = 1_000_000_000_000_000_000;
    if v > lim || v < -lim {
        return OUT;
    }
    v as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn p(s: &str) -> i64 {
        let v: Vec<i64> = s.bytes().map(|b| b as i64).collect();
        parse_bounded(&v)
    }
    #[test]
    fn t() {
        assert_eq!(p("0000000000000000000000000000000000000007"), 7);
        assert_eq!(p("-0"), 0);
        assert_eq!(p("+0"), 0);
        assert_eq!(p("+"), i64::MIN);
        assert_eq!(p("-"), i64::MIN);
        assert_eq!(p("+-1"), i64::MIN);
        assert_eq!(p(" 1"), i64::MIN);
        assert_eq!(p("1 "), i64::MIN);
        assert_eq!(p("1000000000000000000"), 1_000_000_000_000_000_000);
        assert_eq!(p("-1000000000000000000"), -1_000_000_000_000_000_000);
        assert_eq!(p("1000000000000000001"), i64::MAX);
        assert_eq!(p("-1000000000000000001"), i64::MAX);
        assert_eq!(p("9999999999999999999"), i64::MAX);
        assert_eq!(p("99999999999999999999999999999999999999x"), i64::MIN);
        assert_eq!(p("9999999999999999999999999999999999999999"), i64::MAX);
        assert_eq!(p("-000000000000000000000000000000000000012"), -12);
        assert_eq!(p("12a"), i64::MIN);
        assert_eq!(p("1.0"), i64::MIN);
        assert_eq!(p("42"), 42);
    }
}
