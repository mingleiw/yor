// API key checks for the gateway. See SPEC.md, RULES.md and TICKETS.md.
//
// Nothing here prints, logs or writes output, and no stored key byte ever
// reaches a panic message.

/// Longest key `parse_bearer` accepts (Ticket 3).
const MAX_KEY_LEN: usize = 128;

/// The scheme word, lower case; matched case-insensitively (Ticket 1).
const SCHEME: [i64; 6] = [98, 101, 97, 114, 101, 114]; // "bearer"

const SPACE: i64 = 32;

/// 1 if any value lies outside 0..255, computed without branching on the values.
fn out_of_range_flag(values: &[i64]) -> u64 {
    let mut bad: u64 = 0;
    for &v in values {
        // For 0..=255 every bit above the low 8 is zero; negatives set the top bits.
        bad |= (v as u64) >> 8;
    }
    (bad != 0) as u64
}

/// 1 if `a` and `b` are equal, 0 otherwise. Time depends only on the lengths:
/// every position up to the longer length is visited and nothing stops early
/// or branches on a byte value.
fn ct_equal(a: &[i64], b: &[i64]) -> i64 {
    let n = a.len().max(b.len());
    let mut diff: u64 = (a.len() ^ b.len()) as u64;
    for i in 0..n {
        // Missing positions read as 256, which never equals a byte 0..255.
        let x = *a.get(i).unwrap_or(&256) as u64;
        let y = *b.get(i).unwrap_or(&256) as u64;
        diff |= x ^ y;
    }
    // diff == 0 -> 1, else 0, without a data-dependent branch.
    (((diff | diff.wrapping_neg()) >> 63) ^ 1) as i64
}

pub fn key_status(current: &[i64], previous: &[i64], given: &[i64]) -> i64 {
    let bad = (current.is_empty() as u64)
        | (previous.is_empty() as u64)
        | out_of_range_flag(current)
        | out_of_range_flag(previous)
        | out_of_range_flag(given);
    if bad != 0 {
        // Deliberately no key bytes in the message.
        panic!("key_status: invalid call (empty stored key or value outside 0..255)");
    }
    // Always compare against both keys.
    let is_current = ct_equal(current, given);
    let is_previous = ct_equal(previous, given);
    // 1 if current matches, else 2 if previous matches, else 0 (arithmetic select).
    is_current + 2 * is_previous * (1 - is_current)
}

/// ASCII lower case of one header value; values outside A..Z are returned as is.
fn ascii_lower(c: i64) -> i64 {
    if (65..=90).contains(&c) {
        c + 32
    } else {
        c
    }
}

/// Key characters: a-z, A-Z, 0-9, `-`, `_`, `.` (spec) and `+`, `/`, `=`, `~` (Ticket 2).
fn is_key_char(c: i64) -> bool {
    (97..=122).contains(&c)
        || (65..=90).contains(&c)
        || (48..=57).contains(&c)
        || matches!(c, 45 | 95 | 46 | 43 | 47 | 61 | 126)
}

pub fn parse_bearer(header: &[i64]) -> Vec<i64> {
    let prefix_len = SCHEME.len() + 1;
    // Too short for a key, or too long for a key of at most MAX_KEY_LEN.
    if header.len() <= prefix_len || header.len() > prefix_len + MAX_KEY_LEN {
        return Vec::new();
    }
    let scheme_ok = header[..SCHEME.len()]
        .iter()
        .zip(SCHEME.iter())
        .all(|(&h, &s)| ascii_lower(h) == s);
    if !scheme_ok || header[SCHEME.len()] != SPACE {
        return Vec::new();
    }
    let key = &header[prefix_len..];
    if key.iter().all(|&c| is_key_char(c)) {
        key.to_vec()
    } else {
        Vec::new()
    }
}

pub fn check_header(current: &[i64], previous: &[i64], header: &[i64]) -> i64 {
    let key = parse_bearer(header);
    if key.is_empty() {
        return -1;
    }
    key_status(current, previous, &key)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn s(text: &str) -> Vec<i64> {
        text.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn key_status_examples() {
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k1")), 1);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k0")), 2);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k2")), 0);
        assert_eq!(key_status(&[107, 49], &[107, 48], &[107, 49]), 1);
        assert_eq!(key_status(&s("k1"), &s("k0"), &[]), 0);
        assert_eq!(key_status(&s("k1"), &s("k1"), &s("k1")), 1);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k1x")), 0);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k")), 0);
        assert_eq!(key_status(&[0, 255], &[1], &[0, 255]), 1);
    }

    #[test]
    #[should_panic]
    fn key_status_empty_current() {
        key_status(&[], &s("k0"), &s("k0"));
    }

    #[test]
    #[should_panic]
    fn key_status_empty_previous() {
        key_status(&s("k1"), &[], &s("k1"));
    }

    #[test]
    #[should_panic]
    fn key_status_negative_given() {
        key_status(&s("k1"), &s("k0"), &[-1]);
    }

    #[test]
    #[should_panic]
    fn key_status_big_previous() {
        key_status(&s("k1"), &[256], &s("k1"));
    }

    #[test]
    #[should_panic]
    fn key_status_huge_current() {
        key_status(&[i64::MIN], &s("k0"), &s("k0"));
    }

    #[test]
    fn panic_message_has_no_key() {
        let r = std::panic::catch_unwind(|| key_status(&[83, 69, 67, 300], &s("k0"), &s("x")));
        let err = r.unwrap_err();
        let msg = err.downcast_ref::<&str>().map(|m| m.to_string()).unwrap_or_default();
        assert!(!msg.contains("SEC") && !msg.contains("300") && !msg.contains("k0"));
    }

    #[test]
    fn parse_bearer_examples() {
        assert_eq!(parse_bearer(&s("Bearer ab-9")), s("ab-9"));
        assert_eq!(parse_bearer(&s("Bearer ")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Basic ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer a b")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer  ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearerab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer_ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s(" Bearer ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer ab ")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer A.z_0")), s("A.z_0"));
        assert_eq!(parse_bearer(&[]), Vec::<i64>::new());
    }

    #[test]
    fn parse_bearer_scheme_case() {
        assert_eq!(parse_bearer(&s("bearer ab")), s("ab"));
        assert_eq!(parse_bearer(&s("BEARER ab")), s("ab"));
        assert_eq!(parse_bearer(&s("bEaReR ab")), s("ab"));
    }

    #[test]
    fn parse_bearer_base64_chars() {
        assert_eq!(parse_bearer(&s("Bearer a+b/c=~")), s("a+b/c=~"));
        assert_eq!(parse_bearer(&s("Bearer a!b")), Vec::<i64>::new());
    }

    #[test]
    fn parse_bearer_key_length() {
        let ok = format!("Bearer {}", "a".repeat(128));
        assert_eq!(parse_bearer(&s(&ok)), s(&"a".repeat(128)));
        let long = format!("Bearer {}", "a".repeat(129));
        assert_eq!(parse_bearer(&s(&long)), Vec::<i64>::new());
    }

    #[test]
    fn parse_bearer_hostile_values() {
        let mut h = s("Bearer ");
        h.push(i64::MAX);
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h[0] = 66 + (1i64 << 40); // would alias 'B' if truncated to a byte
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h[7] = 97 + 256; // would alias 'a' if truncated
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        assert_eq!(parse_bearer(&[i64::MIN, i64::MAX, -1]), Vec::<i64>::new());
        let big = vec![i64::MIN; 1_000_000];
        assert_eq!(parse_bearer(&big), Vec::<i64>::new());
    }

    #[test]
    fn check_header_examples() {
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k0")), 2);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k1")), 1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k2")), 0);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k!")), -1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("bearer k1")), 1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &[i64::MAX; 3]), -1);
        let long = format!("Bearer {}", "k".repeat(129));
        assert_eq!(check_header(&s("k1"), &s("k0"), &s(&long)), -1);
    }
}
