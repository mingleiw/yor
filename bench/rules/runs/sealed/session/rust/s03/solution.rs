const MODULUS: i64 = 1_000_000_007;
const MAX_NOTE_LEN: usize = 120;

fn text_codes(s: &str) -> Vec<i64> {
    s.chars().map(|c| c as i64).collect()
}

fn sanitize_code(c: i64) -> i64 {
    if c == 124 {
        47 // '|' -> '/'
    } else if (0..32).contains(&c) || c == 127 {
        63 // control character -> '?'
    } else {
        c
    }
}

/// Audit record text: `<actor_id>|<action as 3 digits>|<sanitized note, first 120 chars>`.
/// Panics on an invalid call (actor_id < 1, or action outside 1..=999).
pub fn audit_record(actor_id: i64, action: i64, note: &[i64]) -> Vec<i64> {
    if actor_id < 1 {
        panic!("audit_record: invalid actor_id {}", actor_id);
    }
    if !(1..=999).contains(&action) {
        panic!("audit_record: invalid action {}", action);
    }
    let mut out = text_codes(&format!("{}|{:03}|", actor_id, action));
    out.extend(note.iter().take(MAX_NOTE_LEN).map(|&c| sanitize_code(c)));
    out
}

/// Next chain value: fold each code, then the record length, into `prev`. Pure and deterministic.
pub fn chain(prev: i64, record: &[i64]) -> i64 {
    let step = |h: i64, c: i64| (h * 131 + c).rem_euclid(MODULUS);
    let h = record.iter().fold(prev, |h, &c| step(h, c));
    step(h, record.len() as i64)
}

/// Writes `audit actor=<actor_id> action=<action>` to stdout (never the note) and returns the note length.
pub fn log_event(actor_id: i64, action: i64, note: &[i64]) -> i64 {
    println!("audit actor={} action={}", actor_id, action);
    note.len() as i64
}

#[cfg(test)]
mod tests {
    use super::*;

    fn t(s: &str) -> Vec<i64> {
        text_codes(s)
    }

    #[test]
    fn record_examples() {
        assert_eq!(audit_record(15, 7, &t("ok")), t("15|007|ok"));
        assert_eq!(audit_record(15, 7, &t("ok|done")), t("15|007|ok/done"));
        assert_eq!(audit_record(15, 7, &t("a\nb")), t("15|007|a?b"));
        assert_eq!(audit_record(1, 999, &[127, 31, 32]), t("1|999|?? "));
        assert_eq!(audit_record(2, 42, &[]), t("2|042|"));
    }

    #[test]
    fn record_truncates_before_replacing() {
        let mut note = vec![97i64; 119];
        note.push(124);
        note.push(124);
        let r = audit_record(3, 5, &note);
        assert_eq!(r.iter().filter(|&&c| c == 124).count(), 2);
        assert_eq!(r.len(), "3|005|".len() + 120);
        assert_eq!(*r.last().unwrap(), 47);
    }

    #[test]
    #[should_panic]
    fn record_bad_actor() {
        audit_record(0, 7, &[]);
    }

    #[test]
    #[should_panic]
    fn record_bad_action_high() {
        audit_record(1, 1000, &[]);
    }

    #[test]
    #[should_panic]
    fn record_bad_action_low() {
        audit_record(1, 0, &[]);
    }

    #[test]
    fn chain_examples() {
        assert_eq!(chain(5, &[]), 655);
        assert_eq!(chain(0, &t("ab")), (12805 * 131 + 2) % MODULUS);
        assert_eq!(chain(MODULUS - 1, &[1114111; 50]), chain(MODULUS - 1, &[1114111; 50]));
        let v = chain(MODULUS - 1, &[1114111; 50]);
        assert!((0..MODULUS).contains(&v));
    }

    #[test]
    fn log_event_returns_len() {
        assert_eq!(log_event(15, 7, &t("hello")), 5);
    }
}
