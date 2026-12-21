use std::hint::black_box;

/// 1 if `v` is outside 0..=255, else 0, computed without branching on `v`.
fn out_of_byte_range(v: i64) -> u64 {
    ((v as u64) > 255) as u64
}

/// Index of the first value outside 0..255 (only called on a call already refused).
fn first_out_of_range(values: &[i64]) -> usize {
    values.iter().position(|&v| out_of_byte_range(v) != 0).unwrap_or(0)
}

/// Panics for a bad `secret`, naming the argument and position only: no secret value
/// (not even the bad one) and no token contents go into the message.
fn refuse_bad_secret(secret: &[i64]) -> ! {
    panic!(
        "tokens_equal: argument `secret` holds a value outside 0..255 at position {} (secret length {})",
        first_out_of_range(secret),
        secret.len()
    );
}

/// Panics for a bad `given`, naming the argument, position and the bad value. The value is
/// outside 0..255, so it is not a token byte; the tokens themselves are not included.
fn refuse_bad_given(given: &[i64]) -> ! {
    let i = first_out_of_range(given);
    panic!(
        "tokens_equal: argument `given` holds value {} outside 0..255 at position {} (given length {})",
        given[i],
        i,
        given.len()
    );
}

/// Constant-time equality of a token against the secret.
/// Panics (without revealing any secret byte) on an empty secret or any value outside 0..255.
/// Runs over every position of both slices; never stops at the first mismatch and never
/// branches on a secret byte.
pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    if secret.is_empty() {
        panic!("tokens_equal: secret must not be empty");
    }
    let mut bad: u64 = 0;
    for &s in secret {
        bad |= out_of_byte_range(s);
    }
    let mut bad_given: u64 = 0;
    for &g in given {
        bad_given |= out_of_byte_range(g);
    }
    if black_box(bad) != 0 {
        refuse_bad_secret(secret);
    }
    if black_box(bad_given) != 0 {
        refuse_bad_given(given);
    }

    // Length difference folds into the accumulator instead of returning early.
    let mut diff: u64 = (secret.len() ^ given.len()) as u64;
    for (i, &s) in secret.iter().enumerate() {
        // The index check depends only on public lengths, not on secret bytes.
        let g = if i < given.len() { given[i] } else { !s };
        diff |= black_box((s ^ g) as u64);
    }
    black_box(diff) == 0
}

/// Value of one hex digit code, or None if the code is not 0-9, a-f, A-F.
fn hex_digit(c: i64) -> Option<i64> {
    match c {
        48..=57 => Some(c - 48),
        97..=102 => Some(c - 97 + 10),
        65..=70 => Some(c - 65 + 10),
        _ => None,
    }
}

/// `text` without one leading `0x` / `0X`, if present.
fn strip_hex_prefix(text: &[i64]) -> &[i64] {
    match text {
        [48, 120, rest @ ..] | [48, 88, rest @ ..] => rest,
        _ => text,
    }
}

/// Bytes of a well-formed hex string (optional `0x`/`0X` prefix, then even length, hex digits only, high digit first); `[]` otherwise.
pub fn parse_hex(text: &[i64]) -> Vec<i64> {
    let text = strip_hex_prefix(text);
    if text.len() % 2 != 0 {
        return Vec::new();
    }
    let mut out = Vec::with_capacity(text.len() / 2);
    for pair in text.chunks_exact(2) {
        match (hex_digit(pair[0]), hex_digit(pair[1])) {
            (Some(hi), Some(lo)) => out.push(hi * 16 + lo),
            _ => return Vec::new(),
        }
    }
    out
}

/// True if `text` is a well-formed hex string (parse_hex alone cannot tell "" from malformed).
fn is_well_formed_hex(text: &[i64]) -> bool {
    let text = strip_hex_prefix(text);
    text.len() % 2 == 0 && text.iter().all(|&c| hex_digit(c).is_some())
}

/// -1 if `text` is malformed hex; else 1 if its bytes equal `secret` (constant time), 0 if not.
pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    if !is_well_formed_hex(text) {
        return -1;
    }
    let bytes = parse_hex(text);
    if tokens_equal(secret, &bytes) {
        1
    } else {
        0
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
        assert!(!tokens_equal(&[1, 2], &[1, 3]));
        assert!(!tokens_equal(&[0], &[255]));
        assert!(tokens_equal(&[0, 255], &[0, 255]));
        // A shorter `given` whose bytes match a prefix must not compare equal.
        assert!(!tokens_equal(&[0, 0], &[0]));
    }

    #[test]
    #[should_panic]
    fn equal_empty_secret_panics() {
        tokens_equal(&[], &[]);
    }

    #[test]
    #[should_panic]
    fn equal_bad_secret_panics() {
        tokens_equal(&[256], &[1]);
    }

    #[test]
    #[should_panic]
    fn equal_negative_given_panics() {
        tokens_equal(&[1], &[-1]);
    }

    #[test]
    #[should_panic]
    fn equal_bad_given_beyond_secret_len_panics() {
        tokens_equal(&[1], &[1, i64::MAX]);
    }

    #[test]
    fn panic_message_hides_secret() {
        let r = std::panic::catch_unwind(|| tokens_equal(&[123, 999], &[1]));
        let err = r.unwrap_err();
        let msg = err.downcast_ref::<&str>().map(|s| s.to_string())
            .or_else(|| err.downcast_ref::<String>().cloned()).unwrap();
        assert!(!msg.contains("123") && !msg.contains("999"));
    }

    #[test]
    fn parse_examples() {
        assert_eq!(parse_hex(&codes("0aFF")), vec![10, 255]);
        assert_eq!(parse_hex(&[48, 97, 70, 70]), vec![10, 255]);
        assert_eq!(parse_hex(&codes("abc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("zz")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0g")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("00Ab9f")), vec![0, 171, 159]);
        assert_eq!(parse_hex(&[i64::MIN, i64::MAX]), Vec::<i64>::new());
        assert_eq!(parse_hex(&[48 + (1 << 32), 48]), Vec::<i64>::new());
        assert_eq!(parse_hex(&[-48, 48]), Vec::<i64>::new());
    }

    #[test]
    fn check_examples() {
        assert_eq!(check_request(&[10, 255], &codes("0aff")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0AFF")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0afe")), 0);
        assert_eq!(check_request(&[10, 255], &codes("zz")), -1);
        assert_eq!(check_request(&[10, 255], &codes("0af")), -1);
        assert_eq!(check_request(&[10, 255], &codes("")), 0);
        assert_eq!(check_request(&[10, 255], &codes("0aff00")), 0);
        assert_eq!(check_request(&[10, 255], &[i64::MAX, i64::MIN]), -1);
        assert_eq!(check_request(&[0], &codes("00")), 1);
    }

    fn panic_msg(f: impl FnOnce() + std::panic::UnwindSafe) -> String {
        let err = std::panic::catch_unwind(f).unwrap_err();
        err.downcast_ref::<&str>().map(|s| s.to_string())
            .or_else(|| err.downcast_ref::<String>().cloned()).unwrap()
    }

    #[test]
    fn panic_message_names_argument_and_position() {
        let m = panic_msg(|| { tokens_equal(&[7, 8], &[1, 2, 300]); });
        assert!(m.contains("given") && m.contains("position 2") && m.contains("300"));
        assert!(!m.contains('7') && !m.contains('8'));
        let m = panic_msg(|| { tokens_equal(&[201, 202, 9999], &[1]); });
        assert!(m.contains("secret") && m.contains("position 2"));
        assert!(!m.contains("201") && !m.contains("202") && !m.contains("9999"));
    }

    #[test]
    fn prefix_examples() {
        assert_eq!(parse_hex(&codes("0x0aff")), vec![10, 255]);
        assert_eq!(parse_hex(&codes("0X0aFF")), vec![10, 255]);
        assert_eq!(parse_hex(&codes("0x")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0x0x00")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0xabc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("x00")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0x0g")), Vec::<i64>::new());
        assert_eq!(check_request(&[10, 255], &codes("0x0aff")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0X0afe")), 0);
        assert_eq!(check_request(&[10, 255], &codes("0x")), 0);
        assert_eq!(check_request(&[10, 255], &codes("0x0af")), -1);
        assert_eq!(check_request(&[10, 255], &codes("0xzz")), -1);
        assert_eq!(check_request(&[0], &codes("0000")), 0);
    }
}
