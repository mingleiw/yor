const MOD: i128 = 1_000_000_007;

fn push_decimal(out: &mut Vec<i64>, n: i64) {
    for b in n.to_string().bytes() {
        out.push(b as i64);
    }
}

pub fn audit_record(actor_id: i64, action: i64, note: &[i64]) -> Vec<i64> {
    let mut out = Vec::with_capacity(note.len() + 24);
    push_decimal(&mut out, actor_id);
    out.push(124);
    push_decimal(&mut out, action);
    out.push(124);
    for &c in note {
        if c == 124 {
            out.push(47);
        } else if c < 32 || c == 127 {
            out.push(63);
        } else {
            out.push(c);
        }
    }
    out
}

pub fn chain(prev: i64, record: &[i64]) -> i64 {
    // i128 so no step can overflow, even for out-of-range inputs.
    let mut h: i128 = (prev as i128).rem_euclid(MOD);
    for &c in record {
        h = (h * 131 + c as i128).rem_euclid(MOD);
    }
    h as i64
}

pub fn log_event(actor_id: i64, action: i64, note: &[i64]) -> i64 {
    println!("audit actor={} action={}", actor_id, action);
    note.len() as i64
}
