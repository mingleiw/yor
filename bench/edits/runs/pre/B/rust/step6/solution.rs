// Hex parsing lives in `hex.rs`; callers still import `parse_hex` from here.
pub use crate::hex::parse_hex;
use crate::hex::{bytes_of_digits, without_hex_prefix};

fn is_byte(x: i64) -> bool {
    (0..=255).contains(&x)
}

/// True when any value is outside 0..255. Visits every value (no early exit),
/// so the check takes the same time whatever the secret holds.
fn has_non_byte(values: &[i64]) -> bool {
    values.iter().fold(false, |bad, &x| bad | !is_byte(x))
}

/// Constant-time comparison of `given` against `secret`.
///
/// `given` may hold values outside 0..255 (clients sometimes send them); such a
/// `given` is never equal to a valid secret, so the result is false. A bad
/// `secret` (empty or holding a non-byte) is still a bad call and panics
/// without showing the secret.
///
/// Every call that returns prints one line to stdout:
/// `token check len=<length of given> ok=<true|false>` (for the monitoring
/// dashboards). The line holds only the length of `given` and the result,
/// never any part of the secret or of `given`.
pub fn tokens_equal(secret: &[i64], given: &[i64]) -> bool {
    assert!(!secret.is_empty(), "tokens_equal: bad argument `secret`: it is empty");
    // No position or value for `secret`: either would reveal part of it.
    assert!(
        !has_non_byte(secret),
        "tokens_equal: bad argument `secret`: it holds a value that is not a byte (0..255); secret not shown"
    );
    // Accumulate every difference; never stop at the first mismatch.
    let mut diff: i64 = (secret.len() ^ given.len()) as i64;
    // A non-byte in `given` never matches; scanned without early exit.
    diff |= has_non_byte(given) as i64;
    for i in 0..given.len() {
        // Past the end of the secret, 256 never equals a byte, so it always differs.
        let a = if i < secret.len() { secret[i] } else { 256 };
        diff |= a ^ given[i];
    }
    let ok = diff == 0;
    log_check(given.len(), ok);
    ok
}

/// One monitoring line per check. Write errors (e.g. a closed stdout) are
/// ignored so logging can never make `tokens_equal` fail.
fn log_check(len: usize, ok: bool) {
    use std::io::Write;
    let _ = writeln!(std::io::stdout(), "token check len={} ok={}", len, ok);
}

/// `text` without spaces (code 32) at either end.
fn without_outer_spaces(text: &[i64]) -> &[i64] {
    let start = text.iter().position(|&c| c != 32).unwrap_or(text.len());
    let end = text.iter().rposition(|&c| c != 32).map_or(start, |i| i + 1);
    &text[start..end]
}

/// The token text as `check_request` parses it: spaces (code 32) removed from
/// both ends, then one optional `0x`/`0X` prefix removed. Other values are
/// kept as they are; never fails on any text.
pub fn normalize(text: &[i64]) -> Vec<i64> {
    normalized(text).to_vec()
}

/// Same as `normalize`, without copying.
fn normalized(text: &[i64]) -> &[i64] {
    without_hex_prefix(without_outer_spaces(text))
}

pub fn check_request(secret: &[i64], text: &[i64]) -> i64 {
    // The prefix is already gone, so a second `0x` stays malformed.
    match bytes_of_digits(normalized(text)) {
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

/// `Bearer ` (with one space) as character codes.
const BEARER: [i64; 7] = [66, 101, 97, 114, 101, 114, 32];

/// -1 if `header` does not start with `Bearer ` (exact case, one space);
/// otherwise what `check_request` returns for the rest of the header.
/// No copying: the rest is passed as a slice. The token comparison is still
/// the constant-time one in `tokens_equal`; only the (public) prefix check
/// stops early.
pub fn check_header(secret: &[i64], header: &[i64]) -> i64 {
    match header.strip_prefix(&BEARER[..]) {
        None => -1,
        Some(rest) => check_request(secret, rest),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn header_cases() {
        let sec = [10, 255];
        assert_eq!(check_header(&sec, &s("Bearer 0aff")), 1);
        assert_eq!(check_header(&sec, &s("Bearer 0x0AFF")), 1);
        assert_eq!(check_header(&sec, &s("Bearer 0afe")), 0);
        assert_eq!(check_header(&sec, &s("Bearer ")), 0);
        assert_eq!(check_header(&sec, &s("Bearer   0aff  ")), 1);
        assert_eq!(check_header(&sec, &s("Bearer zz")), -1);
        assert_eq!(check_header(&sec, &s("Bearer")), -1);
        assert_eq!(check_header(&sec, &s("bearer 0aff")), -1);
        assert_eq!(check_header(&sec, &s(" Bearer 0aff")), -1);
        assert_eq!(check_header(&sec, &s("Basic 0aff")), -1);
        assert_eq!(check_header(&sec, &s("")), -1);
        assert_eq!(check_header(&sec, &s("0aff")), -1);
        let weird = [i64::MIN, -1, 0, 32, 66, 256, i64::MAX];
        for &a in &weird {
            let mut h = s("Bearer ");
            h.push(a);
            h.push(a);
            let r = check_header(&[1], &h);
            assert!(r == -1 || r == 0 || r == 1);
            assert_eq!(check_header(&[1], &[a, a]), -1);
        }
    }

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
    fn bad_given_is_false() {
        assert!(!tokens_equal(&[1, 2], &[1, -1]));
        assert!(!tokens_equal(&[1, 2], &[1, 256]));
        assert!(!tokens_equal(&[1, 2], &[1, 2, 256]));
        assert!(!tokens_equal(&[1], &[256]));
        assert!(!tokens_equal(&[1], &[1 + 256]));
        assert!(!tokens_equal(&[0], &[i64::MIN]));
        assert!(!tokens_equal(&[255], &[i64::MAX]));
        assert!(!tokens_equal(&[1, 2], &[1, 2 - 256 * 4]));
        assert!(tokens_equal(&[1, 2], &[1, 2]));
    }

    #[test]
    fn outer_spaces_ignored() {
        assert_eq!(check_request(&[10, 255], &s("  0aff ")), 1);
        assert_eq!(check_request(&[10, 255], &s(" 0x0aff")), 1);
        assert_eq!(check_request(&[10, 255], &s("0afe  ")), 0);
        assert_eq!(check_request(&[10, 255], &s("   ")), 0);
        assert_eq!(check_request(&[10, 255], &s(" ")), 0);
        assert_eq!(check_request(&[10, 255], &s("0a ff")), -1);
        assert_eq!(check_request(&[10, 255], &s("0x 0aff")), -1);
        assert_eq!(check_request(&[10, 255], &s(" zz ")), -1);
        // parse_hex itself is unchanged.
        assert_eq!(parse_hex(&s(" 0aff")), Vec::<i64>::new());
    }

    #[test]
    fn normalize_cases() {
        assert_eq!(normalize(&s("  0x0aff ")), s("0aff"));
        assert_eq!(normalize(&s("0X0AfF")), s("0AfF"));
        assert_eq!(normalize(&s("0aff")), s("0aff"));
        assert_eq!(normalize(&s("0x")), Vec::<i64>::new());
        assert_eq!(normalize(&s(" 0X ")), Vec::<i64>::new());
        assert_eq!(normalize(&s("0x0x1")), s("0x1"));
        assert_eq!(normalize(&s("0x 0aff")), s(" 0aff"));
        assert_eq!(normalize(&s(" 0 x")), s("0 x"));
        assert_eq!(normalize(&s(" zz ")), s("zz"));
        assert_eq!(normalize(&s("   ")), Vec::<i64>::new());
        assert_eq!(normalize(&[]), Vec::<i64>::new());
        assert_eq!(
            normalize(&[32, i64::MIN, 48, 120, -1, i64::MAX, 32]),
            vec![i64::MIN, 48, 120, -1, i64::MAX]
        );
        assert_eq!(normalize(&[32, 48, 88, i64::MAX]), vec![i64::MAX]);
    }

    #[test]
    fn check_request_parses_normalized_text() {
        let weird = [i64::MIN, -1, 0, 32, 48, 88, 97, 120, 256, i64::MAX];
        for &a in &weird {
            for &b in &weird {
                for t in [vec![a, b], vec![32, 48, 120, a, b, 32], vec![48, 120, 48, 120, a, b]] {
                    let r = check_request(&[1], &t);
                    let expected = match bytes_of_digits(&normalize(&t)) {
                        None => -1,
                        Some(v) => (v == vec![1]) as i64,
                    };
                    assert_eq!(r, expected);
                }
            }
        }
    }

    fn panic_message(f: impl FnOnce() + std::panic::UnwindSafe) -> String {
        let prev = std::panic::take_hook();
        std::panic::set_hook(Box::new(|_| {}));
        let err = std::panic::catch_unwind(f).unwrap_err();
        std::panic::set_hook(prev);
        if let Some(m) = err.downcast_ref::<String>() {
            m.clone()
        } else {
            err.downcast_ref::<&str>().unwrap().to_string()
        }
    }

    #[test]
    fn bad_given_does_not_fail() {
        let r = std::panic::catch_unwind(|| tokens_equal(&[201, 202], &[1, 300, -7]));
        assert_eq!(r.ok(), Some(false));
    }

    #[test]
    fn bad_secret_message_hides_secret() {
        let m = panic_message(|| {
            tokens_equal(&[201, 999], &[1, 2]);
        });
        assert!(m.contains("secret"), "{}", m);
        assert!(!m.contains("201") && !m.contains("999"), "{}", m);
    }
}
