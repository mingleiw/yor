pub fn audit_record(actor_id: i64, action: i64, note: &[i64]) -> Vec<i64> {
    assert!(actor_id >= 1, "actor id must be positive");
    assert!((1..=999).contains(&action), "unknown action code");
    let mut out: Vec<i64> = format!("{}|{}|", actor_id, action)
        .bytes()
        .map(|b| b as i64)
        .collect();
    out.extend(note.iter().map(|&c| sanitized_note_char(c)));
    out
}

/// A note character as it appears in an audit record. `|` must stay replaced: the
/// record has exactly two `|` separators (module rule), so a note cannot add one.
fn sanitized_note_char(c: i64) -> i64 {
    match c {
        9 => 32,                       // tab -> space
        c if c < 32 || c == 127 => 63, // other control characters -> '?'
        124 => 47,                     // '|' -> '/'
        c => c,
    }
}

pub fn chain(prev: i64, record: &[i64]) -> i64 {
    let mut h = prev;
    for &c in record {
        h = (h * 131 + c) % 1_000_000_007;
    }
    h
}

pub fn log_event(actor_id: i64, action: i64, note: &[i64]) -> i64 {
    // The note itself is never logged: it may hold personal data or forged log lines.
    println!("audit actor={} action={}", actor_id, action);
    note.len() as i64
}

#[cfg(test)]
mod tests {
    use super::*;

    fn t(s: &str) -> Vec<i64> {
        s.chars().map(|c| c as i64).collect()
    }

    #[test]
    fn records() {
        assert_eq!(audit_record(15, 7, &t("ok|done")), t("15|7|ok/done"));
        assert_eq!(audit_record(15, 7, &t("a\nb")), t("15|7|a?b"));
        assert_eq!(audit_record(15, 7, &t("a\tb")), t("15|7|a b"));
        assert_eq!(audit_record(1, 999, &[0, 31, 127, 128, 1114111]), {
            let mut v = t("1|999|");
            v.extend([63, 63, 63, 128, 1114111]);
            v
        });
    }

    #[test]
    #[should_panic]
    fn bad_actor() {
        audit_record(0, 7, &[]);
    }

    #[test]
    #[should_panic]
    fn bad_action() {
        audit_record(1, 1000, &[]);
    }

    #[test]
    fn chains() {
        assert_eq!(chain(0, &t("ab")), 12805);
        assert_eq!(chain(5, &[]), 5);
        assert_eq!(chain(1_000_000_006, &[1114111; 50]), {
            let mut h: i128 = 1_000_000_006;
            for _ in 0..50 {
                h = (h * 131 + 1114111) % 1_000_000_007;
            }
            h as i64
        });
    }

    #[test]
    fn logs() {
        assert_eq!(log_event(15, 7, &t("hello")), 5);
    }
}
