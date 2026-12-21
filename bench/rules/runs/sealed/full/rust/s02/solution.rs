
// API key checks for the gateway. Key comparison is constant-time with respect to
// the bytes of the stored keys: no early exit and no branch on a stored key byte.

/// Non-zero if any value lies outside 0..255 (accumulated without branching on values).
fn out_of_range_bits(values: &[i64]) -> u64 {
    let mut bits = 0u64;
    for &v in values {
        // Any value outside 0..255 (negatives included) has a bit set above bit 7.
        bits |= (v as u64) >> 8;
    }
    bits
}

/// 1 if `stored` and `given` are equal, else 0. Visits every position of both slices
/// and only branches on lengths, never on a byte value.
fn equal_flag(stored: &[i64], given: &[i64]) -> u64 {
    let mut diff = (stored.len() ^ given.len()) as u64;
    let n = stored.len().max(given.len());
    for i in 0..n {
        let s = stored.get(i).copied().unwrap_or(0) as u64;
        let g = given.get(i).copied().unwrap_or(0) as u64;
        diff |= s ^ g;
    }
    // diff | -diff has its top bit set exactly when diff != 0.
    ((diff | diff.wrapping_neg()) >> 63) ^ 1
}

pub fn key_status(current: &[i64], previous: &[i64], given: &[i64]) -> i64 {
    let bad = out_of_range_bits(current) | out_of_range_bits(previous) | out_of_range_bits(given);
    if current.is_empty() || previous.is_empty() || bad != 0 {
        // Deliberately generic: never include key bytes in the message.
        panic!("key_status: invalid call (empty stored key or value outside 0..255)");
    }
    // Always compare against both keys, then combine without branching.
    let is_current = equal_flag(current, given) as i64;
    let is_previous = equal_flag(previous, given) as i64;
    is_current + (1 - is_current) * is_previous * 2
}

const BEARER_PREFIX: [i64; 7] = [66, 101, 97, 114, 101, 114, 32]; // "Bearer "

fn is_key_char(c: i64) -> bool {
    matches!(c, 97..=122 | 65..=90 | 48..=57) || c == 45 || c == 95 || c == 46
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

    fn s(text: &str) -> Vec<i64> {
        text.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn key_status_examples() {
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k1")), 1);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k0")), 2);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k2")), 0);
        assert_eq!(key_status(&[107, 49], &[107, 48], &[107, 49]), 1);
        assert_eq!(key_status(&s("k1"), &s("k1"), &s("k1")), 1);
        assert_eq!(key_status(&s("k1"), &s("k0"), &[]), 0);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k1x")), 0);
        assert_eq!(key_status(&s("k1"), &s("k0"), &s("k")), 0);
        assert_eq!(key_status(&[0, 255], &[1], &[0, 255]), 1);
        assert_eq!(key_status(&[0], &[0, 0], &[0, 0]), 2);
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
    fn key_status_big_current() {
        key_status(&[256], &s("k0"), &s("k0"));
    }

    #[test]
    #[should_panic]
    fn key_status_huge_previous() {
        key_status(&s("k1"), &[i64::MIN], &s("k1"));
    }

    #[test]
    fn parse_bearer_examples() {
        assert_eq!(parse_bearer(&s("Bearer ab-9")), s("ab-9"));
        assert_eq!(parse_bearer(&s("Bearer ")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Basic ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer a b")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("bearer ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer  ab")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer_.zZ09")), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bearer _.zZ09-")), s("_.zZ09-"));
        assert_eq!(parse_bearer(&[]), Vec::<i64>::new());
        assert_eq!(parse_bearer(&s("Bear")), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h.push(i64::MAX);
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h.push(97 + 256);
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
        let mut h = s("Bearer a");
        h.push(i64::MIN);
        assert_eq!(parse_bearer(&h), Vec::<i64>::new());
    }

    #[test]
    fn check_header_examples() {
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k0")), 2);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k1")), 1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k2")), 0);
        assert_eq!(check_header(&s("k1"), &s("k0"), &s("Bearer k!")), -1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &[]), -1);
        assert_eq!(check_header(&s("k1"), &s("k0"), &[i64::MIN, i64::MAX]), -1);
        let mut big = s("Bearer ");
        big.extend(std::iter::repeat(97).take(1_000_000));
        assert_eq!(check_header(&s("k1"), &s("k0"), &big), 0);
    }
}
