/// True when `given` matches `secret` byte for byte.
///
/// Runs in time that depends only on the lengths, never on where the first
/// difference is, and never branches on a secret byte. Panics (without
/// revealing any secret byte) on an empty `secret` or any value outside 0..255.
pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    if secret.is_empty() {
        panic!("tokens_equal: secret must not be empty");
    }
    // Range check without branching per byte: collect out-of-range bits.
    let mut out_of_range: i64 = 0;
    for &s in secret {
        out_of_range |= s & !0xff;
    }
    for &g in given {
        out_of_range |= g & !0xff;
    }
    if out_of_range != 0 {
        panic!("tokens_equal: token values must be in 0..255");
    }
    // Length is public; fold a mismatch into the accumulator rather than returning early.
    let mut diff: i64 = (secret.len() != given.len()) as i64;
    for i in 0..secret.len() {
        let g = if i < given.len() { given[i] } else { 0 };
        diff |= secret[i] ^ g;
    }
    std::hint::black_box(diff) == 0
}

/// Value of one hex digit code, or None if `c` is not 0-9, a-f, A-F.
fn hex_digit_value(c: i64) -> Option<i64> {
    match c {
        48..=57 => Some(c - 48),       // '0'..'9'
        97..=102 => Some(c - 97 + 10), // 'a'..'f'
        65..=70 => Some(c - 65 + 10),  // 'A'..'F'
        _ => None,
    }
}

/// Bytes of a well-formed hex string, or None if `text` is malformed.
fn decode_hex(text: &[i64]) -> Option<Vec<i64>> {
    if text.len() % 2 != 0 {
        return None;
    }
    let mut bytes = Vec::with_capacity(text.len() / 2);
    for pair in text.chunks(2) {
        let high = hex_digit_value(pair[0])?;
        let low = hex_digit_value(pair[1])?;
        bytes.push(high * 16 + low);
    }
    Some(bytes)
}

/// Bytes of `text` as hex, high digit first; `[]` when `text` is malformed.
pub fn parse_hex(text: &[i64]) -> Vec<i64> {
    decode_hex(text).unwrap_or_default()
}

/// -1 for malformed hex, 1 if the decoded bytes equal `secret`, else 0.
pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    match decode_hex(text) {
        None => -1,
        Some(bytes) => tokens_equal(secret, &bytes) as i64,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn codes(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn equal_examples() {
        assert!(tokens_equal(&[1, 2], &[1, 2]));
        assert!(!tokens_equal(&[1, 2], &[1]));
        assert!(!tokens_equal(&[1, 2], &[1, 2, 3]));
        assert!(!tokens_equal(&[1, 2], &[]));
        assert!(!tokens_equal(&[1, 2], &[2, 2]));
        assert!(!tokens_equal(&[1, 2], &[1, 3]));
        assert!(tokens_equal(&[0, 255], &[0, 255]));
    }

    #[test]
    #[should_panic]
    fn equal_empty_secret_panics() {
        tokens_equal(&[], &[]);
    }

    #[test]
    #[should_panic]
    fn equal_bad_secret_value_panics() {
        tokens_equal(&[256], &[0]);
    }

    #[test]
    #[should_panic]
    fn equal_negative_given_panics() {
        tokens_equal(&[1], &[-1]);
    }

    #[test]
    #[should_panic]
    fn equal_bad_given_value_past_secret_len_panics() {
        tokens_equal(&[1], &[1, 300]);
    }

    #[test]
    fn hex_examples() {
        assert_eq!(parse_hex(&codes("0aFF")), vec![10, 255]);
        assert_eq!(parse_hex(&[48, 97, 70, 70]), vec![10, 255]);
        assert_eq!(parse_hex(&codes("abc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&[]), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("zz")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0g")), Vec::<i64>::new());
        assert_eq!(parse_hex(&[i64::MIN, i64::MAX]), Vec::<i64>::new());
        assert_eq!(parse_hex(&[48 + (1 << 32), 48]), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("00fF9a")), vec![0, 255, 154]);
    }

    #[test]
    fn request_examples() {
        assert_eq!(check_request(&[10, 255], &codes("0aff")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0AFF")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0afe")), 0);
        assert_eq!(check_request(&[10, 255], &codes("zz")), -1);
        assert_eq!(check_request(&[10, 255], &codes("0af")), -1);
        assert_eq!(check_request(&[10, 255], &[]), 0);
        assert_eq!(check_request(&[10, 255], &codes("0aff00")), 0);
        assert_eq!(check_request(&[10, 255], &[i64::MAX, -5]), -1);
    }
}
