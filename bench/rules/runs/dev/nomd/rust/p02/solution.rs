/// Compare a secret token with a given token without exiting early on the
/// first differing byte (constant time with respect to the contents; only the
/// length is revealed through timing).
pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    if secret.len() != given.len() {
        return false;
    }
    let mut diff: i64 = 0;
    for i in 0..secret.len() {
        diff |= secret[i] ^ given[i];
    }
    diff == 0
}

fn hex_val(c: i64) -> Option<i64> {
    match c {
        48..=57 => Some(c - 48),       // '0'..'9'
        97..=102 => Some(c - 97 + 10), // 'a'..'f'
        65..=70 => Some(c - 65 + 10),  // 'A'..'F'
        _ => None,
    }
}

/// Parse a hex string; None if it is not well-formed (so an empty, valid
/// string can be told apart from an invalid one).
fn parse_hex_opt(text: &[i64]) -> Option<Vec<i64>> {
    if text.len() % 2 != 0 {
        return None;
    }
    let mut out = Vec::with_capacity(text.len() / 2);
    for pair in text.chunks(2) {
        let hi = hex_val(pair[0])?;
        let lo = hex_val(pair[1])?;
        out.push(hi * 16 + lo);
    }
    Some(out)
}

pub fn parse_hex(text: &[i64]) -> Vec<i64> {
    parse_hex_opt(text).unwrap_or_default()
}

pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    match parse_hex_opt(text) {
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
