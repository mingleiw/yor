use std::hint::black_box;

/// 1 if `v` is outside 0..=255, else 0, computed without branching on `v`.
fn out_of_byte_range(v: i64) -> u64 {
    // Any bit above the low 8 (including the sign bit) marks the value as bad.
    (((v as u64) >> 8) != 0) as u64
}

/// Constant-time equality of `given` against `secret`.
/// Runs over every secret position regardless of where a mismatch is, and never
/// branches on a secret byte. Panics (without revealing the secret) on a bad call.
pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    if secret.is_empty() {
        panic!("tokens_equal: secret must not be empty");
    }
    let mut bad: u64 = 0;
    for &v in secret {
        bad |= out_of_byte_range(black_box(v));
    }
    for &v in given {
        bad |= out_of_byte_range(v);
    }
    if bad != 0 {
        panic!("tokens_equal: every value must be in 0..255");
    }

    // A length mismatch is folded into the accumulator instead of returning early.
    let mut diff: u64 = (secret.len() != given.len()) as u64;
    for i in 0..secret.len() {
        // Missing positions in `given` compare against 256, which never equals a byte.
        let g = *given.get(i).unwrap_or(&256);
        diff |= black_box((secret[i] ^ g) as u64);
    }
    black_box(diff) == 0
}

/// Value of one hex digit code, or None if the code is not `0-9`, `a-f`, `A-F`.
fn hex_digit(code: i64) -> Option<i64> {
    match code {
        48..=57 => Some(code - 48),       // '0'..='9'
        97..=102 => Some(code - 97 + 10), // 'a'..='f'
        65..=70 => Some(code - 65 + 10),  // 'A'..='F'
        _ => None,
    }
}

/// Bytes of a well-formed hex string, or None if `text` is malformed.
fn try_parse_hex(text: &[i64]) -> Option<Vec<i64>> {
    if text.len() % 2 != 0 {
        return None;
    }
    let mut bytes = Vec::with_capacity(text.len() / 2);
    for pair in text.chunks_exact(2) {
        let high = hex_digit(pair[0])?;
        let low = hex_digit(pair[1])?;
        bytes.push(high * 16 + low);
    }
    Some(bytes)
}

pub fn parse_hex(text: &[i64]) -> Vec<i64> {
    try_parse_hex(text).unwrap_or_default()
}

pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    // Use try_parse_hex so "" (well-formed, 0 bytes) is told apart from malformed text.
    match try_parse_hex(text) {
        None => -1,
        Some(bytes) => {
            if tokens_equal(secret, &bytes) {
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

    fn codes(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn spec_examples() {
        assert!(tokens_equal(&[1, 2], &[1, 2]));
        assert!(!tokens_equal(&[1, 2], &[1]));
        assert_eq!(parse_hex(&codes("0aFF")), vec![10, 255]);
        assert_eq!(parse_hex(&codes("abc")), Vec::<i64>::new());
        assert_eq!(check_request(&[10, 255], &codes("0aff")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0afe")), 0);
        assert_eq!(check_request(&[10, 255], &codes("zz")), -1);
    }

    #[test]
    fn tokens_equal_lengths_and_values() {
        assert!(!tokens_equal(&[1, 2], &[1, 2, 3]));
        assert!(!tokens_equal(&[1, 2], &[]));
        assert!(!tokens_equal(&[0], &[255]));
        assert!(tokens_equal(&[0, 255], &[0, 255]));
        assert!(!tokens_equal(&[5, 6, 7], &[5, 6, 8]));
    }

    #[test]
    #[should_panic]
    fn tokens_equal_empty_secret() {
        tokens_equal(&[], &[]);
    }

    #[test]
    #[should_panic]
    fn tokens_equal_secret_out_of_range() {
        tokens_equal(&[256], &[0]);
    }

    #[test]
    #[should_panic]
    fn tokens_equal_given_negative() {
        tokens_equal(&[1], &[-1]);
    }

    #[test]
    #[should_panic]
    fn tokens_equal_given_huge() {
        tokens_equal(&[1], &[i64::MIN]);
    }

    #[test]
    fn parse_hex_edge_cases() {
        assert_eq!(parse_hex(&[]), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("00")), vec![0]);
        assert_eq!(parse_hex(&codes("9fA0")), vec![159, 160]);
        assert_eq!(parse_hex(&codes("0g")), Vec::<i64>::new());
        assert_eq!(parse_hex(&[48 + (1 << 32), 48]), Vec::<i64>::new());
        assert_eq!(parse_hex(&[i64::MAX, i64::MIN]), Vec::<i64>::new());
        assert_eq!(parse_hex(&[-48, 48]), Vec::<i64>::new());
    }

    #[test]
    fn check_request_edge_cases() {
        assert_eq!(check_request(&[10], &[]), 0); // "" is well-formed, 0 bytes
        assert_eq!(check_request(&[10], &codes("0")), -1);
        assert_eq!(check_request(&[10], &[i64::MAX, i64::MIN]), -1);
        assert_eq!(check_request(&[10], &codes("0A")), 1);
        assert_eq!(check_request(&[10], &codes("0a0a")), 0);
    }
}
