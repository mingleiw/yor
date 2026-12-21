//! Hex parsing for request text. `solution` re-exports `parse_hex`.

fn hexval(c: i64) -> i64 {
    match c {
        48..=57 => c - 48,
        97..=102 => c - 87,
        65..=70 => c - 55,
        _ => -1,
    }
}

/// The text after an optional `0x` / `0X` prefix (only one prefix is removed).
pub(crate) fn without_hex_prefix(text: &[i64]) -> &[i64] {
    if text.len() >= 2 && text[0] == 48 && (text[1] == 120 || text[1] == 88) {
        &text[2..]
    } else {
        text
    }
}

/// The bytes of a well-formed hex string, or None if it is malformed.
pub(crate) fn hex_bytes(text: &[i64]) -> Option<Vec<i64>> {
    bytes_of_digits(without_hex_prefix(text))
}

/// The bytes of hex digits with any prefix already removed (a `0x` here is
/// malformed), or None if they are malformed.
pub(crate) fn bytes_of_digits(digits: &[i64]) -> Option<Vec<i64>> {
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

#[cfg(test)]
mod tests {
    use super::*;

    fn s(t: &str) -> Vec<i64> {
        t.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn hex_bytes_cases() {
        assert_eq!(hex_bytes(&s("0aFF")), Some(vec![10, 255]));
        assert_eq!(hex_bytes(&s("")), Some(vec![]));
        assert_eq!(hex_bytes(&s("0x")), Some(vec![]));
        assert_eq!(hex_bytes(&s("abc")), None);
        assert_eq!(hex_bytes(&s("0x0x")), None);
        assert_eq!(hex_bytes(&[i64::MIN, i64::MAX]), None);
        assert_eq!(parse_hex(&s("0X0AfF")), vec![10, 255]);
    }
}
