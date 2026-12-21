/// Compare two byte keys without exiting early on the first mismatch
/// (the comparison time does not depend on where the keys differ).
fn keys_equal(a: &[i64], b: &[i64]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut diff: i64 = 0;
    for i in 0..a.len() {
        diff |= a[i] ^ b[i];
    }
    diff == 0
}

pub fn key_status(current: &[i64], previous: &[i64], given: &[i64]) -> i64 {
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
    (c >= 'a' as i64 && c <= 'z' as i64)
        || (c >= 'A' as i64 && c <= 'Z' as i64)
        || (c >= '0' as i64 && c <= '9' as i64)
        || c == '-' as i64
        || c == '_' as i64
        || c == '.' as i64
}

pub fn parse_bearer(header: &[i64]) -> Vec<i64> {
    let prefix: Vec<i64> = "Bearer ".bytes().map(|b| b as i64).collect();
    if header.len() <= prefix.len() {
        return Vec::new();
    }
    if header[..prefix.len()] != prefix[..] {
        return Vec::new();
    }
    let key = &header[prefix.len()..];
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
