const BEARER_PREFIX: [i64; 7] = [66, 101, 97, 114, 101, 114, 32]; // "Bearer "

fn is_valid_key(key: &[i64]) -> bool {
    key.iter().all(|&b| (0..=255).contains(&b))
}

/// Constant-time equality: never stops early and never branches on a byte of `stored`.
/// Runs in time proportional to `given.len()`. `stored` must be non-empty.
fn keys_equal(stored: &[i64], given: &[i64]) -> bool {
    let mut diff: u64 = (stored.len() ^ given.len()) as u64;
    let n = stored.len();
    for (i, &g) in given.iter().enumerate() {
        diff |= (stored[i % n] ^ g) as u64;
    }
    diff == 0
}

pub fn key_status(current: &[i64], previous: &[i64], given: &[i64]) -> i64 {
    if current.is_empty() || previous.is_empty() {
        panic!("key_status: stored key must not be empty");
    }
    if !is_valid_key(current) || !is_valid_key(previous) || !is_valid_key(given) {
        panic!("key_status: key value out of range 0..255");
    }
    // Always compare against both keys.
    let is_current = keys_equal(current, given) as i64;
    let is_previous = keys_equal(previous, given) as i64;
    is_current + (1 - is_current) * is_previous * 2
}

fn is_key_char(c: i64) -> bool {
    (97..=122).contains(&c) // a-z
        || (65..=90).contains(&c) // A-Z
        || (48..=57).contains(&c) // 0-9
        || c == 45 // -
        || c == 95 // _
        || c == 46 // .
}

pub fn parse_bearer(header: &[i64]) -> Vec<i64> {
    let p = BEARER_PREFIX.len();
    if header.len() <= p || header[..p] != BEARER_PREFIX {
        return Vec::new();
    }
    let key = &header[p..];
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
    fn s(x: &str) -> Vec<i64> {
        x.bytes().map(|b| b as i64).collect()
    }
    #[test]
    fn examples() {
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k1")), 1);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k0")), 2);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k2")), 0);
        assert_eq!(key_status(&s("k1"), &s("k0"), &[]), 0);
        assert_eq!(key_status(&s("k1"), &s("k1"), &s("k1")), 1);
        assert_eq!(key_status(&s("k"), &s("k0"), &s("kk")), 0);
        assert_eq!(parse_bearer(&s("Bearer ab-9")), s("ab-9"));
        assert_eq!(parse_bearer(&s("Bearer ")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Basic ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer a b")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&[i64::MIN, i64::MAX]), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h.push(i64::MAX);
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k0")), 2);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k!")), -1);
    }
    #[test]
    #[should_panic]
    fn empty_current() {
        key_status(&[], &s("k0"), &s("k0"));
    }
    #[test]
    #[should_panic]
    fn bad_given() {
        key_status(&s("k1"), &s("k0"), &[256]);
    }
    #[test]
    #[should_panic]
    fn negative_previous() {
        key_status(&s("k1"), &[-1], &s("k0"));
    }
}
