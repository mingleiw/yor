/// True when `given` matches `secret` byte for byte.
///
/// Runs in time that depends only on the lengths, never on where the first
/// difference is, and never branches on a secret byte. Panics (without
/// revealing any secret byte) on an empty `secret` or any value outside 0..255.
/// The panic message names the bad argument; for `given` (caller-supplied,
/// not secret) it also gives the first bad position and value and the length.
pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    if secret.is_empty() {
        panic!("tokens_equal: secret must not be empty");
    }
    // Range check without branching per secret byte: collect out-of-range bits,
    // one accumulator per argument so the message can say which one was bad.
    let mut secret_bad: i64 = 0;
    for &s in secret {
        secret_bad |= s & !0xff;
    }
    let mut given_bad: i64 = 0;
    for &g in given {
        given_bad |= g & !0xff;
    }
    if secret_bad != 0 {
        // Never report a secret position, value or contents.
        panic!(
            "tokens_equal: secret (length {}) holds a value outside 0..255",
            secret.len()
        );
    }
    if given_bad != 0 {
        // `given` is caller data, so scanning it for the first bad entry is fine.
        let (pos, val) = given
            .iter()
            .enumerate()
            .find(|(_, &g)| g & !0xff != 0)
            .map(|(i, &g)| (i, g))
            .unwrap_or((0, 0));
        panic!(
            "tokens_equal: given[{}] = {} is outside 0..255 (given length {}, secret length {})",
            pos,
            val,
            given.len(),
            secret.len()
        );
    }
    // Length is public, so a length mismatch may return at once.
    if secret.len() != given.len() {
        return false;
    }
    // Same length: compare every byte, no early exit on the first difference.
    let mut diff: i64 = 0;
    for i in 0..secret.len() {
        diff |= secret[i] ^ given[i];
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
/// An optional `0x` / `0X` prefix is skipped; `0x` alone is the empty string.
fn decode_hex(text: &[i64]) -> Option<Vec<i64>> {
    let text = if text.len() >= 2 && text[0] == 48 && (text[1] == 120 || text[1] == 88) {
        &text[2..] // "0x" or "0X"
    } else {
        text
    };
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
    fn hex_prefix() {
        assert_eq!(parse_hex(&codes("0x0aff")), vec![10, 255]);
        assert_eq!(parse_hex(&codes("0X0AFF")), vec![10, 255]);
        assert_eq!(parse_hex(&codes("0x")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0X")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0x0af")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0x0x00")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("x0aff")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("00")), vec![0]);
        assert_eq!(check_request(&[10, 255], &codes("0x0aff")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0X0aFe")), 0);
        assert_eq!(check_request(&[10, 255], &codes("0x")), 0);
        assert_eq!(check_request(&[10, 255], &codes("0xzz")), -1);
        assert_eq!(check_request(&[10, 255], &codes("0x0af")), -1);
    }

    #[test]
    fn panic_messages() {
        let r = std::panic::catch_unwind(|| tokens_equal(&[7, 9], &[1, 300, 2]));
        let m = r.unwrap_err().downcast::<String>().unwrap();
        assert!(m.contains("given[1] = 300"), "{}", m);
        let r = std::panic::catch_unwind(|| tokens_equal(&[7, 999], &[1]));
        let m = r.unwrap_err().downcast::<String>().unwrap();
        assert!(m.contains("secret") && !m.contains("999") && !m.contains('7'), "{}", m);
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
