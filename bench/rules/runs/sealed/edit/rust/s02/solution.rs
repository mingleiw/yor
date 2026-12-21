fn diff(stored: &[i64], given: &[i64]) -> i64 {
    // every byte of `given` is compared, whatever the stored key holds
    let mut d: i64 = (stored.len() ^ given.len()) as i64;
    for i in 0..given.len() {
        let a = if i < stored.len() { stored[i] } else { 256 };
        d |= a ^ given[i];
    }
    d
}

/// Position of the first value outside 0..255, if any.
fn bad_position(key: &[i64]) -> Option<usize> {
    key.iter().position(|&x| !(0..=255).contains(&x))
}

pub fn key_status(current: &[i64], previous: &[i64], given: &[i64]) -> i64 {
    assert!(!current.is_empty(), "invalid call: `current` key is empty");
    assert!(!previous.is_empty(), "invalid call: `previous` key is empty");
    // Stored keys are never put in a message, not even their bytes.
    if let Some(i) = bad_position(current) {
        panic!("invalid call: `current` key holds a value outside 0..255 at position {}", i);
    }
    if let Some(i) = bad_position(previous) {
        panic!("invalid call: `previous` key holds a value outside 0..255 at position {}", i);
    }
    if let Some(i) = bad_position(given) {
        // `given` holds a non-byte value here, so it cannot equal a stored key.
        panic!(
            "invalid call: `given` key holds a value outside 0..255 at position {} (given key: {:?})",
            i, given
        );
    }
    // Both comparisons always run in full: timing must not depend on where keys differ.
    let is_current = diff(current, given) == 0;
    let is_previous = diff(previous, given) == 0;
    if is_current { 1 } else if is_previous { 2 } else { 0 }
}

fn key_char(c: i64) -> bool {
    (97..=122).contains(&c) || (65..=90).contains(&c) || (48..=57).contains(&c) || c == 45 || c == 95 || c == 46
}

/// True if `header` starts with "Bearer " with the word in any letter case.
fn has_bearer_prefix(header: &[i64]) -> bool {
    const UPPER: [i64; 6] = [66, 69, 65, 82, 69, 82]; // "BEARER"
    header.len() >= 7
        && UPPER.iter().zip(header).all(|(&u, &c)| c == u || c == u + 32)
        && header[6] == 32
}

pub fn parse_bearer(header: &[i64]) -> Vec<i64> {
    if header.len() < 8 || !has_bearer_prefix(header) {
        return vec![];
    }
    let key = &header[7..];
    if key.iter().all(|&c| key_char(c)) { key.to_vec() } else { vec![] }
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

    fn s(t: &str) -> Vec<i64> {
        t.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn key_status_examples() {
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k1")), 1);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k0")), 2);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k2")), 0);
        assert_eq!(key_status(&s("k1"), &s("k0"), &[]), 0);
        assert_eq!(key_status(&s("k1"), &s("k1"), &s("k1")), 1);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k1x")), 0);
        assert_eq!(key_status(&s("k1x"), &s("k0"), &s("k1")), 0);
    }

    #[test]
    fn parse_bearer_examples() {
        assert_eq!(parse_bearer(&s("Bearer ab-9")), s("ab-9"));
        assert_eq!(parse_bearer(&s("Bearer ")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Basic ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer a b")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("bearer ab")), s("ab"));
        assert_eq!(parse_bearer(&s("BEARER ab")), s("ab"));
        assert_eq!(parse_bearer(&s("bEaReR a.b_C")), s("a.b_C"));
        assert_eq!(parse_bearer(&s("bearer  ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer\tab")), Vec::<i64>::new());
        // "B"+32 etc. only; other offsets of 32 must not match
        assert_eq!(parse_bearer(&[34, 69, 65, 82, 69, 82, 32, 97]), Vec::<i64>::new());
        assert_eq!(parse_bearer(&[i64::MAX, i64::MIN, 0, -1, 5, 6, 7, 8]), Vec::<i64>::new());
        assert_eq!(parse_bearer(&[66 + 32 + (1 << 40), 101, 97, 114, 101, 114, 32, 97]), Vec::<i64>::new());
        assert_eq!(parse_bearer(&[]), Vec::<i64>::new());
    }

    #[test]
    fn check_header_examples() {
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k0")), 2);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("bearer k1")), 1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("BEARER k9")), 0);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k!")), -1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &[i64::MIN, i64::MAX]), -1);
    }

    #[test]
    #[should_panic(expected = "`current` key is empty")]
    fn empty_current_panics() {
        key_status(&[], &s("k0"), &s("k0"));
    }

    #[test]
    #[should_panic(expected = "`previous` key holds a value outside 0..255 at position 1")]
    fn bad_previous_panics_without_key_bytes() {
        key_status(&s("k1"), &[107, 300], &s("k1"));
    }

    #[test]
    fn bad_value_messages() {
        let msg = |f: fn()| {
            let e = std::panic::catch_unwind(f).unwrap_err();
            e.downcast_ref::<String>().cloned().unwrap_or_default()
        };
        let m = msg(|| { key_status(&[107, 49], &[107, -1], &[107, 49]); });
        assert!(m.contains("`previous`") && m.contains("position 1"));
        assert!(!m.contains("107") && !m.contains("-1]"));
        let m = msg(|| { key_status(&[107, 49], &[107, 48], &[107, 256]); });
        assert!(m.contains("`given`") && m.contains("position 1") && m.contains("[107, 256]"));
        assert!(!m.contains("49") && !m.contains("48"));
    }
}
