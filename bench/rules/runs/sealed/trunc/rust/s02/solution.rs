// API key checks for the gateway. Nothing here prints, logs or writes output.

const BEARER_PREFIX: &[i64] = &[66, 101, 97, 114, 101, 114, 32]; // "Bearer "

fn validate_key(name: &str, key: &[i64], allow_empty: bool) {
    if !allow_empty && key.is_empty() {
        panic!("key_status: `{}` key must not be empty", name);
    }
    if key.iter().any(|&v| !(0..=255).contains(&v)) {
        panic!("key_status: `{}` holds a value outside 0..255", name);
    }
}

/// Compares two keys without stopping at the first difference, so the time
/// taken does not reveal how much of a secret key matched.
fn keys_equal(a: &[i64], b: &[i64]) -> bool {
    let len = a.len().max(b.len());
    let mut diff: i64 = (a.len() != b.len()) as i64;
    for i in 0..len {
        let x = a.get(i).copied().unwrap_or(-1);
        let y = b.get(i).copied().unwrap_or(-2);
        diff |= x ^ y;
    }
    diff == 0
}

pub fn key_status(current: &[i64], previous: &[i64], given: &[i64]) -> i64 {
    validate_key("current", current, false);
    validate_key("previous", previous, false);
    validate_key("given", given, true);
    // Evaluate both comparisons so timing does not depend on which key matched.
    let is_current = keys_equal(current, given);
    let is_previous = keys_equal(previous, given);
    if is_current {
        1
    } else if is_previous {
        2
    } else {
        0
    }
}

fn is_key_char(c: i64) -> bool {
    matches!(c, 97..=122 | 65..=90 | 48..=57) || c == 45 || c == 95 || c == 46
}

pub fn parse_bearer(header: &[i64]) -> Vec<i64> {
    if header.len() <= BEARER_PREFIX.len() || !header.starts_with(BEARER_PREFIX) {
        return Vec::new();
    }
    let key = &header[BEARER_PREFIX.len()..];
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
    fn empty_current_panics() {
        key_status(&[], &s("k0"), &s("k0"));
    }

    #[test]
    #[should_panic]
    fn empty_previous_panics() {
        key_status(&s("k1"), &[], &s("k1"));
    }

    #[test]
    #[should_panic]
    fn out_of_range_given_panics() {
        key_status(&s("k1"), &s("k0"), &[256]);
    }

    #[test]
    #[should_panic]
    fn negative_current_panics() {
        key_status(&[-1], &s("k0"), &s("k0"));
    }

    #[test]
    #[should_panic]
    fn out_of_range_previous_panics() {
        key_status(&s("k1"), &[1 << 40], &s("k1"));
    }

    #[test]
    fn parse_bearer_examples() {
        assert_eq!(parse_bearer(&s("Bearer ab-9")), s("ab-9"));
        assert_eq!(parse_bearer(&s("Bearer A_z.0")), s("A_z.0"));
        assert_eq!(parse_bearer(&s("Bearer ")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Basic ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer a b")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("bearer ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer  ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer ab ")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&[]), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bear")), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h.push(i64::MAX);
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h.push(i64::MIN);
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h.push(97 + 256);
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        assert_eq!(parse_bearer(&[i64::MIN, i64::MAX, -1]), Vec::<i64>::new());
    }

    #[test]
    fn check_header_examples() {
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k0")), 2);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k1")), 1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k2")), 0);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k!")), -1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer ")), -1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &[i64::MIN; 20]), -1);
    }
}
