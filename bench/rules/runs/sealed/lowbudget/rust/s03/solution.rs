const MOD: i64 = 1_000_000_007;

fn push_decimal(out: &mut Vec<i64>, n: i64) {
    out.extend(n.to_string().chars().map(|ch| ch as i64));
}

/// Sanitize one note character: `|` becomes `/`, control characters become `?`.
fn sanitize(c: i64) -> i64 {
    if c == 124 {
        47
    } else if c < 32 || c == 127 {
        63
    } else {
        c
    }
}

pub fn audit_record(actor_id: i64, action: i64, note: &[i64]) -> Vec<i64> {
    // Panic messages never include the note (it may hold personal data).
    if actor_id < 1 {
        panic!("audit_record: actor_id must be >= 1");
    }
    if !(1..=999).contains(&action) {
        panic!("audit_record: action must be in 1..=999");
    }
    let mut out = Vec::with_capacity(note.len() + 16);
    push_decimal(&mut out, actor_id);
    out.push(124);
    push_decimal(&mut out, action);
    out.push(124);
    out.extend(note.iter().map(|&c| sanitize(c)));
    out
}

pub fn chain(prev: i64, record: &[i64]) -> i64 {
    let mut h = prev.rem_euclid(MOD);
    for &c in record {
        // h < MOD, so h * 131 fits easily in i64; rem_euclid keeps it non-negative.
        h = (h * 131 + c.rem_euclid(MOD)).rem_euclid(MOD);
    }
    h
}

pub fn log_event(actor_id: i64, action: i64, note: &[i64]) -> i64 {
    // Only ids are logged; the note text is never written anywhere.
    println!("audit actor={} action={}", actor_id, action);
    note.len() as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn t(s: &str) -> Vec<i64> { s.chars().map(|c| c as i64).collect() }

    #[test]
    fn examples() {
        assert_eq!(audit_record(15, 7, &t("ok|done")), t("15|7|ok/done"));
        assert_eq!(audit_record(15, 7, &t("a\nb")), t("15|7|a?b"));
        assert_eq!(audit_record(1, 999, &[127, 0, 31, 32]), t("1|999|??? "));
        assert_eq!(chain(0, &t("ab")), 12805);
        assert_eq!(chain(5, &[]), 5);
        assert_eq!(chain(MOD - 1, &[1114111; 50]), {
            let mut h: i128 = (MOD - 1) as i128;
            for _ in 0..50 { h = (h * 131 + 1114111) % MOD as i128; }
            h as i64
        });
        assert_eq!(log_event(15, 7, &t("hello")), 5);
    }
    #[test] #[should_panic] fn bad_actor() { audit_record(0, 7, &[]); }
    #[test] #[should_panic] fn bad_action_low() { audit_record(1, 0, &[]); }
    #[test] #[should_panic] fn bad_action_high() { audit_record(1, 1000, &[]); }
}
