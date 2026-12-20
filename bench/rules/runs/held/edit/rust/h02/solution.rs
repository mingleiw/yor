fn check_codes(codes: &[i64]) {
    assert!(!codes.is_empty(), "no codes stored");
    assert!(codes.iter().all(|&c| (-1..=999999).contains(&c)), "a stored code is out of range");
}

pub fn has_code(codes: &[i64], attempt: i64) -> bool {
    check_codes(codes);
    assert!((0..=999999).contains(&attempt), "attempt is not a 6-digit code");
    let mut found: i64 = 0;
    for &c in codes {
        found |= (c == attempt) as i64;
    }
    found == 1
}

pub fn parse_code(text: &[i64]) -> i64 {
    // Spaces (32) and dashes (45) are ignored anywhere; exactly six digits must remain.
    let mut v = 0i64;
    let mut count = 0usize;
    for &c in text {
        if c == 32 || c == 45 {
            continue;
        }
        if !(48..=57).contains(&c) {
            return -1;
        }
        count += 1;
        if count > 6 {
            return -1;
        }
        v = 10 * v + (c - 48);
    }
    if count == 6 {
        v
    } else {
        -1
    }
}

pub fn redeem(codes: &[i64], text: &[i64]) -> Vec<i64> {
    let mut out = codes.to_vec();
    let v = parse_code(text);
    if v < 0 {
        return out;
    }
    let mut done: i64 = 0;
    for i in 0..out.len() {
        let c = codes[i];
        let take = ((c == v) as i64) * (1 - done);
        done += take;
        out[i] = c - take * (c + 1);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn t(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn parse_code_ignores_spaces_and_dashes() {
        assert_eq!(parse_code(&t("012345")), 12345);
        assert_eq!(parse_code(&t("123-456")), 123456);
        assert_eq!(parse_code(&t(" 12-34 56 ")), 123456);
        assert_eq!(parse_code(&t("123--456")), 123456);
        assert_eq!(parse_code(&t("123 45")), -1);
        assert_eq!(parse_code(&t("1234567")), -1);
        assert_eq!(parse_code(&t("--")), -1);
        assert_eq!(parse_code(&[i64::MIN, i64::MAX]), -1);
    }

    #[test]
    fn redeem_returns_new_list() {
        let codes = vec![42, 7, 7];
        assert_eq!(redeem(&codes, &t("000-007")), vec![42, -1, 7]);
        assert_eq!(codes, vec![42, 7, 7]);
        assert_eq!(redeem(&[42, 7], &t("7")), vec![42, 7]);
    }

    #[test]
    #[should_panic]
    fn has_code_rejects_empty() {
        has_code(&[], 1);
    }
}
