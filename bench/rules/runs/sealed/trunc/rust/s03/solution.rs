const MODULUS: i64 = 1_000_000_007;
const PIPE: i64 = 124;
const SLASH: i64 = 47;
const QUESTION: i64 = 63;

fn digits(n: i64) -> Vec<i64> {
    n.to_string().bytes().map(|b| b as i64).collect()
}

fn is_control(c: i64) -> bool {
    (0..32).contains(&c) || c == 127
}

/// Sanitizes one note character: `|` becomes `/`, control characters become `?`.
fn sanitized(c: i64) -> i64 {
    if c == PIPE {
        SLASH
    } else if is_control(c) {
        QUESTION
    } else {
        c
    }
}

/// Pure. Panics on a bad call (actor_id < 1, or action outside 1..=999).
pub fn audit_record(actor_id: i64, action: i64, note: &[i64]) -> Vec<i64> {
    if actor_id < 1 {
        panic!("audit_record: actor_id must be >= 1, got {}", actor_id);
    }
    if !(1..=999).contains(&action) {
        panic!("audit_record: action must be in 1..=999, got {}", action);
    }
    let mut record = digits(actor_id);
    record.push(PIPE);
    record.extend(digits(action));
    record.push(PIPE);
    record.extend(note.iter().map(|&c| sanitized(c)));
    record
}

/// Pure. Uses i128 and a non-negative remainder so no step can overflow or go negative.
pub fn chain(prev: i64, record: &[i64]) -> i64 {
    let m = MODULUS as i128;
    let mut h = (prev as i128).rem_euclid(m);
    for &c in record {
        h = (h * 131 + c as i128).rem_euclid(m);
    }
    h as i64
}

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
    fn record_examples() {
        assert_eq!(audit_record(15, 7, &text("ok|done")), text("15|7|ok/done"));
        assert_eq!(audit_record(15, 7, &text("a\nb")), text("15|7|a?b"));
        assert_eq!(audit_record(1, 999, &[127, 0, 31, 32, 1114111]), vec![49, 124, 57, 57, 57, 124, 63, 63, 63, 32, 1114111]);
    }

    #[test]
    fn record_never_has_extra_pipes_or_controls() {
        let note: Vec<i64> = (0..200).collect();
        let r = audit_record(3, 4, &note);
        assert_eq!(r.iter().filter(|&&c| c == PIPE).count(), 2);
        assert!(!r.iter().any(|&c| is_control(c)));
    }

    #[test]
    #[should_panic]
    fn record_rejects_actor_zero() { audit_record(0, 1, &[]); }
    #[test]
    #[should_panic]
    fn record_rejects_negative_actor() { audit_record(-5, 1, &[]); }
    #[test]
    #[should_panic]
    fn record_rejects_action_zero() { audit_record(1, 0, &[]); }
    #[test]
    #[should_panic]
    fn record_rejects_action_1000() { audit_record(1, 1000, &[]); }

    #[test]
    fn chain_examples() {
        assert_eq!(chain(0, &text("ab")), 12805);
        assert_eq!(chain(5, &[]), 5);
        let big = chain(MODULUS - 1, &[1114111; 50]);
        let mut h: i128 = (MODULUS - 1) as i128;
        for _ in 0..50 { h = (h * 131 + 1114111) % (MODULUS as i128); }
        assert_eq!(big as i128, h);
    }

    #[test]
    fn log_event_returns_note_length() {
        assert_eq!(log_event(15, 7, &text("hello")), 5);
        assert_eq!(log_event(15, 7, &[]), 0);
    }
}
