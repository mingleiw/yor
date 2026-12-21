fn is_byte(x: i64) -> bool {
    (0..=255).contains(&x)
}

/// True when any value is outside 0..255. Visits every value (no early exit),
/// so the check takes the same time whatever the secret holds.
fn has_non_byte(values: &[i64]) -> bool {
    values.iter().fold(false, |bad, &x| bad | !is_byte(x))
}

pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    assert!(!secret.is_empty(), "empty secret");
    assert!(!has_non_byte(secret), "secret holds a value that is not a byte");
    assert!(!has_non_byte(given), "given holds a value that is not a byte");
    // Accumulate every difference; never stop at the first mismatch.
    let mut diff: i64 = (secret.len() ^ given.len()) as i64;
    for i in 0..given.len() {
        // Past the end of the secret, 256 never equals a byte, so it always differs.
        let a = if i < secret.len() { secret[i] } else { 256 };
        diff |= a ^ given[i];
    }
    diff == 0
}

fn hexval(c: i64) -> i64 {
    match c {
        48..=57 => c - 48,
        97..=102 => c - 87,
        65..=70 => c - 55,
        _ => -1,
    }
}

/// The text after an optional `0x` / `0X` prefix (only one prefix is removed).
fn without_hex_prefix(text: &[i64]) -> &[i64] {
    if text.len() >= 2 && text[0] == 48 && (text[1] == 120 || text[1] == 88) {
        &text[2..]
    } else {
        text
    }
}

/// The bytes of a well-formed hex string, or None if it is malformed.
fn hex_bytes(text: &[i64]) -> Option<Vec<i64>> {
    let digits = without_hex_prefix(text);
    if digits.len() % 2 != 0 {
        return None;
    }
    let mut out = Vec::with_capacity(digits.len() / 2);
    for pair in digits.chunks(2) {
        let (h, l) = (hexval(pair[0]), hexval(pair[1]));
        if h < 0 || l < 0 {
            return None;
        }
        out.push(16 * h + l);
    }
    Some(out)
}

pub fn parse_hex(text: &[i64]) -> Vec<i64> {
    hex_bytes(text).unwrap_or_default()
}

pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    match hex_bytes(text) {
        None => -1,
        Some(b) => {
            if tokens_equal(secret, &b) {
                1
            } else {
                0
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn s(t: &str) -> Vec<i64> {
        t.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn spec_examples() {
        assert!(tokens_equal(&[1, 2], &[1, 2]));
        assert!(!tokens_equal(&[1, 2], &[1]));
        assert!(!tokens_equal(&[1, 2], &[1, 2, 3]));
        assert!(!tokens_equal(&[1], &[]));
        assert_eq!(parse_hex(&s("0aFF")), vec![10, 255]);
        assert_eq!(parse_hex(&[48, 97, 70, 70]), vec![10, 255]);
        assert_eq!(parse_hex(&s("abc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("")), Vec::<i64>::new());
        assert_eq!(check_request(&[10, 255], &s("0aff")), 1);
        assert_eq!(check_request(&[10, 255], &s("0afe")), 0);
        assert_eq!(check_request(&[10, 255], &s("zz")), -1);
        assert_eq!(check_request(&[10, 255], &s("")), 0);
    }

    #[test]
    fn hex_prefix() {
        assert_eq!(parse_hex(&s("0x0aff")), vec![10, 255]);
        assert_eq!(parse_hex(&s("0X0AfF")), vec![10, 255]);
        assert_eq!(parse_hex(&s("0x")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0X")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0x0x")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0xabc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("x0aff")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("00")), vec![0]);
        assert_eq!(check_request(&[10, 255], &s("0x0aff")), 1);
        assert_eq!(check_request(&[10, 255], &s("0X0afe")), 0);
        assert_eq!(check_request(&[10, 255], &s("0x")), 0);
        assert_eq!(check_request(&[10, 255], &s("0xzz")), -1);
        assert_eq!(check_request(&[10, 255], &s("0x0x0aff")), -1);
    }

    #[test]
    fn request_text_never_fails() {
        let weird = [i64::MIN, -1, 0, 48, 120, 256, i64::MAX];
        for &a in &weird {
            for &b in &weird {
                for t in [vec![a], vec![a, b], vec![48, 120, a, b], vec![a, b, a]] {
                    let p = parse_hex(&t);
                    assert!(p.iter().all(|&x| is_byte(x)));
                    let r = check_request(&[1], &t);
                    assert!(r == -1 || r == 0 || r == 1);
                }
            }
        }
    }

    #[test]
    #[should_panic]
    fn empty_secret_panics() {
        tokens_equal(&[], &[1]);
    }

    #[test]
    #[should_panic]
    fn bad_secret_panics() {
        tokens_equal(&[1, 256], &[1, 2]);
    }

    #[test]
    #[should_panic]
    fn bad_given_panics() {
        tokens_equal(&[1, 2], &[1, -1]);
    }
}
