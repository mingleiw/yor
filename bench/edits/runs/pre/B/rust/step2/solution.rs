// Hex parsing lives in `hex.rs`; callers still import `parse_hex` from here.
pub use crate::hex::parse_hex;
use crate::hex::hex_bytes;

fn is_byte(x: i64) -> bool {
    (0..=255).contains(&x)
}

/// True when any value is outside 0..255. Visits every value (no early exit),
/// so the check takes the same time whatever the secret holds.
fn has_non_byte(values: &[i64]) -> bool {
    values.iter().fold(false, |bad, &x| bad | !is_byte(x))
}

pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    assert!(!secret.is_empty(), "empty secret");
    assert!(!has_non_byte(secret), "secret holds a value that is not a byte");
    assert!(!has_non_byte(given), "given holds a value that is not a byte");
    // Accumulate every difference; never stop at the first mismatch.
    let mut diff: i64 = (secret.len() ^ given.len()) as i64;
    for i in 0..given.len() {
        // Past the end of the secret, 256 never equals a byte, so it always differs.
        let a = if i < secret.len() { secret[i] } else { 256 };
        diff |= a ^ given[i];
    }
    diff == 0
}

pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    match hex_bytes(text) {
        None => -1,
        Some(b) => {
            if tokens_equal(secret, &b) {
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

    fn s(t: &str) -> Vec<i64> {
        t.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn spec_examples() {
        assert!(tokens_equal(&[1, 2], &[1, 2]));
        assert!(!tokens_equal(&[1, 2], &[1]));
        assert!(!tokens_equal(&[1, 2], &[1, 2, 3]));
        assert!(!tokens_equal(&[1], &[]));
        assert_eq!(parse_hex(&s("0aFF")), vec![10, 255]);
        assert_eq!(parse_hex(&[48, 97, 70, 70]), vec![10, 255]);
        assert_eq!(parse_hex(&s("abc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("")), Vec::<i64>::new());
        assert_eq!(check_request(&[10, 255], &s("0aff")), 1);
        assert_eq!(check_request(&[10, 255], &s("0afe")), 0);
        assert_eq!(check_request(&[10, 255], &s("zz")), -1);
        assert_eq!(check_request(&[10, 255], &s("")), 0);
    }

    #[test]
    fn hex_prefix() {
        assert_eq!(parse_hex(&s("0x0aff")), vec![10, 255]);
        assert_eq!(parse_hex(&s("0X0AfF")), vec![10, 255]);
        assert_eq!(parse_hex(&s("0x")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0X")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0x0x")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("0xabc")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("x0aff")), Vec::<i64>::new());
        assert_eq!(parse_hex(&s("00")), vec![0]);
        assert_eq!(check_request(&[10, 255], &s("0x0aff")), 1);
        assert_eq!(check_request(&[10, 255], &s("0X0afe")), 0);
        assert_eq!(check_request(&[10, 255], &s("0x")), 0);
        assert_eq!(check_request(&[10, 255], &s("0xzz")), -1);
        assert_eq!(check_request(&[10, 255], &s("0x0x0aff")), -1);
    }

    #[test]
    fn request_text_never_fails() {
        let weird = [i64::MIN, -1, 0, 48, 120, 256, i64::MAX];
        for &a in &weird {
            for &b in &weird {
                for t in [vec![a], vec![a, b], vec![48, 120, a, b], vec![a, b, a]] {
                    let p = parse_hex(&t);
                    assert!(p.iter().all(|&x| is_byte(x)));
                    let r = check_request(&[1], &t);
                    assert!(r == -1 || r == 0 || r == 1);
                }
            }
        }
    }

    #[test]
    #[should_panic]
    fn empty_secret_panics() {
        tokens_equal(&[], &[1]);
    }

    #[test]
    #[should_panic]
    fn bad_secret_panics() {
        tokens_equal(&[1, 256], &[1, 2]);
    }

    #[test]
    #[should_panic]
    fn bad_given_panics() {
        tokens_equal(&[1, 2], &[1, -1]);
    }
}
