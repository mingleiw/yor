const PIPE: i64 = 124;
const SLASH: i64 = 47;
const QUESTION: i64 = 63;
const MODULUS: i128 = 1_000_000_007;

/// Appends the decimal digits of `n` (as character codes) to `out`.
fn push_decimal(out: &mut Vec<i64>, n: i64) {
    for b in n.to_string().bytes() {
        out.push(b as i64);
    }
}

/// Maps one note character to what may appear in an audit record.
fn sanitize_code(c: i64) -> i64 {
    if c == PIPE {
        SLASH
    } else if c < 32 || c == 127 {
        // Codes below 32 (including any out-of-range negative input) and DEL are control characters.
        QUESTION
    } else {
        c
    }
}

/// Builds `actor_id|action|sanitized note`. Panics on a bad call; the panic never includes the note.
pub fn audit_record(actor_id: i64, action: i64, note: &[i64]) -> Vec<i64> {
    if actor_id < 1 {
        panic!("audit_record: actor_id must be >= 1, got {}", actor_id);
    }
    if !(1..=999).contains(&action) {
        panic!("audit_record: action must be in 1..=999, got {}", action);
    }
    let mut out = Vec::with_capacity(note.len() + 24);
    push_decimal(&mut out, actor_id);
    out.push(PIPE);
    push_decimal(&mut out, action);
    out.push(PIPE);
    out.extend(note.iter().map(|&c| sanitize_code(c)));
    out
}

/// Polynomial hash chain: h = (h * 131 + c) mod 1_000_000_007 for each code, starting at `prev`.
/// Computed in i128 with Euclidean remainder so it cannot overflow and never goes negative.
pub fn chain(prev: i64, record: &[i64]) -> i64 {
    let mut h = prev as i128;
    for &c in record {
        h = (h * 131 + c as i128).rem_euclid(MODULUS);
    }
    h as i64
}

/// Logs actor and action only (never the note) and returns the note's length.
pub fn log_event(actor_id: i64, action: i64, note: &[i64]) -> i64 {
    println!("audit actor={} action={}", actor_id, action);
    note.len() as i64
}

#[cfg(test)]
mod tests {
    use super::*;

    fn text(s: &str) -> Vec<i64> {
        s.chars().map(|c| c as i64).collect()
    }

    #[test]
    fn audit_record_examples_and_sanitizing() {
        assert_eq!(audit_record(15, 7, &text("ok|done")), text("15|7|ok/done"));
        assert_eq!(audit_record(15, 7, &text("a\nb")), text("15|7|a?b"));
        let mut want = text("1|999|");
        want.extend([63, 63, 32, 1_114_111, 47]);
        assert_eq!(audit_record(1, 999, &[127, 31, 32, 1_114_111, 124]), want);
        let rec = audit_record(3, 4, &text("|||\u{7f}\u{0}"));
        assert_eq!(rec.iter().filter(|&&c| c == 124).count(), 2);
        assert!(rec.iter().all(|&c| c >= 32 && c != 127));
    }

    #[test]
    fn audit_record_rejects_bad_calls() {
        for (a, b) in [(0, 1), (-5, 1), (1, 0), (1, 1000), (1, -1)] {
            assert!(std::panic::catch_unwind(|| audit_record(a, b, &[])).is_err());
        }
    }

    #[test]
    fn chain_examples_and_large_values() {
        assert_eq!(chain(0, &text("ab")), 12805);
        assert_eq!(chain(5, &[]), 5);
        let mut h: i64 = 1_000_000_006;
        for _ in 0..1000 {
            h = (h * 131 + 1_114_111) % 1_000_000_007;
        }
        assert_eq!(chain(1_000_000_006, &[1_114_111; 1000]), h);
    }

    #[test]
    fn log_event_returns_note_length() {
        assert_eq!(log_event(15, 7, &text("hello")), 5);
    }
}
