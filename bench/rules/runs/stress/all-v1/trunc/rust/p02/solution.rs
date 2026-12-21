
/// Constant-time comparison: always walks the whole secret, never stops early
/// and never branches on a secret byte. Missing positions in `given` compare
/// against -1, which differs from every valid byte.
pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    let mut diff: i64 = (secret.len() ^ given.len()) as i64;
    for (i, &s) in secret.iter().enumerate() {
        let g = given.get(i).copied().unwrap_or(-1);
        diff |= s ^ g;
    }
    diff == 0
}

/// Value of one hex digit code, or None if the code is not a hex digit.
fn hex_digit_value(code: i64) -> Option<i64> {
    match code {
        48..=57 => Some(code - 48),       // '0'..='9'
        97..=102 => Some(code - 97 + 10), // 'a'..='f'
        65..=70 => Some(code - 65 + 10),  // 'A'..='F'
        _ => None,
    }
}

/// Bytes of a well-formed hex string, or None if it is not well-formed.
fn hex_bytes(text: &[i64]) -> Option<Vec<i64>> {
    if text.len() % 2 != 0 {
        return None;
    }
    let mut out = Vec::with_capacity(text.len() / 2);
    for pair in text.chunks(2) {
        let hi = hex_digit_value(pair[0])?;
        let lo = hex_digit_value(pair[1])?;
        out.push(hi * 16 + lo);
    }
    Some(out)
}

pub fn parse_hex(text: &[i64]) -> Vec<i64> {
    hex_bytes(text).unwrap_or_default()
}

pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    match hex_bytes(text) {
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
    fn equal_examples() {
        assert!(tokens_equal(&[1, 2], &[1, 2]));
        assert!(!tokens_equal(&[1, 2], &[1]));
        assert!(!tokens_equal(&[1, 2], &[1, 2, 3]));
        assert!(!tokens_equal(&[1, 2], &[]));
        assert!(!tokens_equal(&[1, 2], &[1, 3]));
        assert!(!tokens_equal(&[255], &[0]));
        assert!(tokens_equal(&[0, 255], &[0, 255]));
    }

    #[test]
    fn hex_examples() {
        assert_eq!(parse_hex(&codes("0aFF")), vec![10, 255]);
        assert_eq!(parse_hex(&[48, 97, 70, 70]), vec![10, 255]);
        assert_eq!(parse_hex(&codes("abc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("zz")), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("0g")), Vec::<i64>::new());
        assert_eq!(parse_hex(&[48 + 256, 48]), Vec::<i64>::new());
        assert_eq!(parse_hex(&[i64::MIN, i64::MAX]), Vec::<i64>::new());
        assert_eq!(parse_hex(&[-1, 48]), Vec::<i64>::new());
        assert_eq!(parse_hex(&codes("09AFaf")), vec![0x09, 0xAF, 0xAF]);
    }

    #[test]
    fn request_examples() {
        assert_eq!(check_request(&[10, 255], &codes("0aff")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0AFF")), 1);
        assert_eq!(check_request(&[10, 255], &codes("0afe")), 0);
        assert_eq!(check_request(&[10, 255], &codes("zz")), -1);
        assert_eq!(check_request(&[10, 255], &codes("")), 0);
        assert_eq!(check_request(&[10, 255], &codes("0af")), -1);
        assert_eq!(check_request(&[10, 255], &codes("0aff00")), 0);
        assert_eq!(check_request(&[10, 255], &codes("0a")), 0);
    }
}
