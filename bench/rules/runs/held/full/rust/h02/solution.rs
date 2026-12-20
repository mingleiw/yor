// Recovery codes. Lookups over stored codes are branch-free and never stop early,
// so their timing does not depend on where (or whether) a code matches.

const MAX_CODE: i64 = 999_999;

/// 1 if `x == 0`, else 0, computed without branching.
fn is_zero_bit(x: i64) -> i64 {
    let nonzero = ((x | x.wrapping_neg()) as u64) >> 63;
    (1 - nonzero) as i64
}

/// 1 if `lo <= x <= hi`, else 0, computed without branching (inputs well inside i64 range
/// are not required: the subtractions are done in i128 so they cannot overflow).
fn in_range_bit(x: i64, lo: i64, hi: i64) -> i64 {
    let below = ((x as i128 - lo as i128) >> 127) & 1; // 1 if x < lo
    let above = ((hi as i128 - x as i128) >> 127) & 1; // 1 if x > hi
    (1 - (below | above)) as i64
}

pub fn has_code(codes: &[i64], attempt: i64) -> bool {
    // Validate without branching per entry; refuse once at the end, never naming a value.
    let mut all_valid: i64 = 1;
    for &c in codes {
        all_valid &= in_range_bit(c, -1, MAX_CODE);
    }
    if codes.is_empty() {
        panic!("has_code: codes must not be empty");
    }
    if all_valid == 0 {
        panic!("has_code: a stored code is out of range -1..999999");
    }
    if !(0..=MAX_CODE).contains(&attempt) {
        panic!("has_code: attempt is out of range 0..999999");
    }
    let mut found: i64 = 0;
    for &c in codes {
        found |= is_zero_bit(c ^ attempt);
    }
    found == 1
}

/// Value of a digit character code, or None if it is not `0`-`9`.
fn digit_value(ch: i64) -> Option<i64> {
    if (48..=57).contains(&ch) {
        Some(ch - 48)
    } else {
        None
    }
}

pub fn parse_code(text: &[i64]) -> i64 {
    let digits: Vec<i64> = match text.len() {
        6 => text.to_vec(),
        7 if text[3] == 32 || text[3] == 45 => {
            text[..3].iter().chain(text[4..].iter()).copied().collect()
        }
        _ => return -1,
    };
    let mut value: i64 = 0;
    for &ch in &digits {
        match digit_value(ch) {
            Some(d) => value = value * 10 + d,
            None => return -1,
        }
    }
    value
}

pub fn redeem(codes: &[i64], text: &[i64]) -> Vec<i64> {
    let target = parse_code(text);
    // 1 when the text is a real code; -1 (not a code) must never match a used slot.
    let usable = in_range_bit(target, 0, MAX_CODE);
    let mut done: i64 = 0;
    let mut out = Vec::with_capacity(codes.len());
    for &c in codes {
        let hit = is_zero_bit(c ^ target) & usable & (1 - done);
        done |= hit;
        let mask = hit.wrapping_neg(); // all ones on the replaced slot, else 0
        out.push((c & !mask) | (-1 & mask));
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn s(t: &str) -> Vec<i64> {
        t.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn has_code_examples() {
        assert!(has_code(&[5, -1, 5], 5));
        assert!(!has_code(&[5, -1], 7));
        assert!(has_code(&[0], 0));
        assert!(has_code(&[999_999], 999_999));
        assert!(!has_code(&[-1, -1], 0));
    }

    #[test]
    #[should_panic]
    fn has_code_empty() {
        has_code(&[], 1);
    }

    #[test]
    #[should_panic]
    fn has_code_bad_entry() {
        has_code(&[1, 1_000_000], 1);
    }

    #[test]
    #[should_panic]
    fn has_code_bad_entry_low() {
        has_code(&[-2], 1);
    }

    #[test]
    #[should_panic]
    fn has_code_bad_attempt() {
        has_code(&[1], -1);
    }

    #[test]
    #[should_panic]
    fn has_code_bad_attempt_high() {
        has_code(&[1], 1_000_000);
    }

    #[test]
    #[should_panic]
    fn has_code_extreme_entry() {
        has_code(&[i64::MIN], 1);
    }

    #[test]
    fn parse_examples() {
        assert_eq!(parse_code(&s("012345")), 12345);
        assert_eq!(parse_code(&[48, 49, 50, 51, 52, 53]), 12345);
        assert_eq!(parse_code(&s("123-456")), 123456);
        assert_eq!(parse_code(&s("123 456")), 123456);
        assert_eq!(parse_code(&s("123 45")), -1);
        assert_eq!(parse_code(&s("12-3456")), -1);
        assert_eq!(parse_code(&s("000000")), 0);
        assert_eq!(parse_code(&s("999999")), 999999);
        assert_eq!(parse_code(&s("")), -1);
        assert_eq!(parse_code(&s("1234567")), -1);
        assert_eq!(parse_code(&s("123--56")), -1);
        assert_eq!(parse_code(&s("123_456")), -1);
        assert_eq!(parse_code(&s("12345a")), -1);
        assert_eq!(parse_code(&s("-12345")), -1);
        assert_eq!(parse_code(&s(" 12345")), -1);
        assert_eq!(parse_code(&s("123-45-")), -1);
        assert_eq!(parse_code(&[i64::MIN, 49, 50, 51, 52, 53]), -1);
        assert_eq!(parse_code(&[i64::MAX; 7]), -1);
        assert_eq!(parse_code(&[49, 50, 51, 45 + (1 << 32), 52, 53, 54]), -1);
        assert_eq!(parse_code(&[48 + 256, 49, 50, 51, 52, 53]), -1);
    }

    #[test]
    fn redeem_examples() {
        assert_eq!(redeem(&[42, 7, 7], &s("000007")), vec![42, -1, 7]);
        assert_eq!(redeem(&[42, 7], &s("7")), vec![42, 7]);
        assert_eq!(redeem(&[-1, 5], &s("abc")), vec![-1, 5]);
        assert_eq!(redeem(&[-1, 5], &[]), vec![-1, 5]);
        assert_eq!(redeem(&[0, 0], &s("000-000")), vec![-1, 0]);
        assert_eq!(redeem(&[1, 2, 3], &s("000003")), vec![1, 2, -1]);
        assert_eq!(redeem(&[1, 2, 3], &s("000004")), vec![1, 2, 3]);
        let codes = vec![9, 9];
        let out = redeem(&codes, &s("000009"));
        assert_eq!(codes, vec![9, 9]);
        assert_eq!(out, vec![-1, 9]);
    }
}
