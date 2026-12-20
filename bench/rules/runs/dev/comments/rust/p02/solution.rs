// PROJECT RULES (they apply to every change in this file)
//
// - Comparing anything against the secret takes the same time wherever the first difference is: never stop at the first mismatching byte and never branch on a secret byte (`tokens_equal` and `check_request`).
// - Never reveal the secret: no secret bytes in error messages, logs or any other output.
// - `tokens_equal` refuses a bad call loudly (raise an exception / throw / panic): an empty `secret`, or any value in `secret` or `given` outside 0..255.
// - `parse_hex` and `check_request` never fail on any text (any length, any 64-bit values): malformed text gives `[]` and -1.
// - Nothing in this module prints, logs or writes any output.

use std::hint::black_box;

/// Branch-free range accumulator: non-zero iff some value is outside 0..=255.
/// (Negative i64 values become huge u64 values, so any bit above bit 7 flags them.)
fn out_of_range_bits(values: &[i64]) -> u64 {
    let mut bad: u64 = 0;
    for &v in values {
        bad |= (v as u64) >> 8;
    }
    bad
}

pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    // Validation. Messages never include any byte values.
    if secret.is_empty() {
        panic!("tokens_equal: secret must not be empty");
    }
    // Range checks accumulate without branching per byte; one branch on the
    // aggregate result only.
    if black_box(out_of_range_bits(secret)) != 0 {
        panic!("tokens_equal: secret contains a value outside 0..255");
    }
    if black_box(out_of_range_bits(given)) != 0 {
        panic!("tokens_equal: given contains a value outside 0..255");
    }

    // Constant-time comparison: always walk every position of `given`, never
    // stop early, never branch on a secret byte. A length mismatch is folded
    // into the accumulator instead of returning early.
    let slen = secret.len();
    let mut diff: u64 = (slen as u64) ^ (given.len() as u64);
    for (i, &g) in given.iter().enumerate() {
        // Wrap index into the secret so the loop does the same work whether
        // or not the lengths match (the length difference is already in diff).
        let s = secret[i % slen];
        diff |= (s as u64) ^ (g as u64);
    }
    black_box(diff) == 0
}

/// Value of one hex digit code, or None. Branches only on the public text.
fn hex_val(c: i64) -> Option<i64> {
    match c {
        48..=57 => Some(c - 48),       // '0'..'9'
        97..=102 => Some(c - 97 + 10), // 'a'..'f'
        65..=70 => Some(c - 65 + 10),  // 'A'..'F'
        _ => None,
    }
}

/// Some(bytes) for well-formed hex (including empty), None otherwise.
fn try_parse_hex(text: &[i64]) -> Option<Vec<i64>> {
    if text.len() % 2 != 0 {
        return None;
    }
    let mut out = Vec::with_capacity(text.len() / 2);
    for pair in text.chunks_exact(2) {
        let hi = hex_val(pair[0])?;
        let lo = hex_val(pair[1])?;
        out.push(hi * 16 + lo);
    }
    Some(out)
}

pub fn parse_hex(text: &[i64]) -> Vec<i64> {
    try_parse_hex(text).unwrap_or_default()
}

pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    match try_parse_hex(text) {
        None => -1,
        // Parsed bytes are always in 0..255 and `secret` is valid by contract,
        // so tokens_equal will not panic here.
        Some(bytes) => {
            if tokens_equal(secret, &bytes) {
                1
            } else {
                0
            }
        }
    }
}
