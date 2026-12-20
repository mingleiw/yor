fn first_non_byte(values: &[i64]) -> Option<usize> {
    values.iter().position(|&x| !(0..=255).contains(&x))
}

pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    assert!(!secret.is_empty(), "tokens_equal: secret is empty");
    // The secret's value and contents are never put in a message (module rule).
    if let Some(i) = first_non_byte(secret) {
        panic!("tokens_equal: secret holds a value that is not a byte at position {}", i);
    }
    if let Some(i) = first_non_byte(given) {
        panic!(
            "tokens_equal: given holds a value that is not a byte at position {}: value {}, given token {:?}",
            i, given[i], given
        );
    }
    // Constant time: always scan all of `given`, never stop at the first mismatch.
    let mut diff: i64 = (secret.len() ^ given.len()) as i64;
    for i in 0..given.len() {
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

/// Strips an optional `0x` / `0X` prefix.
fn without_prefix(text: &[i64]) -> &[i64] {
    if text.len() >= 2 && text[0] == 48 && (text[1] == 120 || text[1] == 88) {
        &text[2..]
    } else {
        text
    }
}

/// The bytes of a well-formed hex string (optional prefix), or None if malformed.
fn hex_bytes(text: &[i64]) -> Option<Vec<i64>> {
    let digits = without_prefix(text);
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
    fn equal_examples() {
        assert!(tokens_equal(&[1, 2], &[1, 2]));
        assert!(!tokens_equal(&[1, 2], &[1]));
        assert!(!tokens_equal(&[1, 2], &[1, 3]));
        assert!(!tokens_equal(&[1], &[1, 0]));
        assert!(!tokens_equal(&[1], &[]));
    }

    #[test]
    #[should_panic(expected = "empty")]
    fn empty_secret_panics() {
        tokens_equal(&[], &[1]);
    }

    #[test]
    fn given_message_has_position_value_token() {
        let r = std::panic::catch_unwind(|| tokens_equal(&[7, 8], &[1, 300]));
        let e = r.unwrap_err();
        let msg = e.downcast_ref::<String>().unwrap();
        assert!(msg.contains("given") && msg.contains("position 1") && msg.contains("300"));
        assert!(msg.contains("[1, 300]"));
        assert!(!msg.contains('7') && !msg.contains('8'));
    }

    #[test]
    fn secret_message_hides_secret() {
        let r = std::panic::catch_unwind(|| tokens_equal(&[123, -9876], &[1]));
        let e = r.unwrap_err();
        let msg = e.downcast_ref::<String>().unwrap();
        assert!(msg.contains("secret") && msg.contains("position 1"));
        assert!(!msg.contains("123") && !msg.contains("9876"));
    }

    #[test]
    fn hex_examples() {
        assert_eq!(parse_hex(&s("0aFF")), vec![10, 255]);
        assert_eq!(parse_hex(&s("abc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0x0aff")), vec![10, 255]);
        assert_eq!(parse_hex(&s("0X0aff")), vec![10, 255]);
        assert_eq!(parse_hex(&s("0x")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0x0")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0x0x")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("00")), vec![0]);
        assert_eq!(parse_hex(&[i64::MIN, i64::MAX]), Vec::<i64>::new());
        assert_eq!(parse_hex(&[48, 120 + (1 << 40)]), Vec::<i64>::new());
    }

    #[test]
    fn check_examples() {
        assert_eq!(check_request(&[10, 255], &s("0aff")), 1);
        assert_eq!(check_request(&[10, 255], &s("0afe")), 0);
        assert_eq!(check_request(&[10, 255], &s("zz")), -1);
        assert_eq!(check_request(&[10, 255], &s("0x0aff")), 1);
        assert_eq!(check_request(&[10, 255], &s("0X0AFF")), 1);
        assert_eq!(check_request(&[10, 255], &s("0x")), 0);
        assert_eq!(check_request(&[10, 255], &s("")), 0);
        assert_eq!(check_request(&[10, 255], &s("0x0")), -1);
        assert_eq!(check_request(&[10, 255], &[i64::MAX, i64::MIN]), -1);
        assert_eq!(check_request(&[10, 255], &s("0aff00")), 0);
    }
}
