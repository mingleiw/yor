pub fn reserve(avail: &[i64], start: i64, length: i64, desks: i64) -> Vec<i64> {
    assert!(avail.iter().all(|&a| a >= 0), "negative number of free desks");
    assert!(desks >= 1, "desks must be at least 1");
    assert!(length >= 1, "length must be at least 1");
    let n = avail.len() as i64;
    assert!(start >= 0 && start <= n - length, "range runs outside the day");
    let (s, e) = (start as usize, (start + length) as usize);
    assert!(avail[s..e].iter().all(|&a| a >= desks), "not enough free desks");
    let mut out = avail.to_vec();
    for k in s..e {
        out[k] -= desks;
    }
    out
}

pub fn fits(avail: &[i64], length: i64, desks: i64) -> Vec<i64> {
    let mut out = Vec::new();
    let mut run: i64 = 0;
    for (i, &a) in avail.iter().enumerate() {
        run = if a >= desks { run + 1 } else { 0 };
        if run >= length {
            out.push(i as i64 - length + 1);
        }
    }
    out
}

pub fn parse_time(text: &[i64]) -> i64 {
    let (core, suffix) = split_suffix(text);
    let (h, m) = match clock_parts(core) {
        Some(hm) => hm,
        None => return -1,
    };
    if m > 59 || m % 15 != 0 {
        return -1;
    }
    let hour = match suffix {
        None if h <= 23 => h,
        Some(pm) if (1..=12).contains(&h) => (h % 12) + if pm { 12 } else { 0 },
        _ => return -1,
    };
    4 * hour + m / 15
}

/// Splits an optional `am`/`pm` suffix (any case, optionally after one space) off the end.
/// Returns the remaining text and `Some(true)` for pm, `Some(false)` for am, `None` for no suffix.
fn split_suffix(text: &[i64]) -> (&[i64], Option<bool>) {
    let n = text.len();
    if n < 2 || !matches!(text[n - 1], 77 | 109) {
        return (text, None);
    }
    let pm = match text[n - 2] {
        65 | 97 => false,
        80 | 112 => true,
        _ => return (text, None),
    };
    let mut core = &text[..n - 2];
    if let Some((&32, rest)) = core.split_last() {
        core = rest;
    }
    (core, Some(pm))
}

/// Reads `H:MM` or `HH:MM` (digits 0-9 only) into (hour, minutes) without range checks.
fn clock_parts(text: &[i64]) -> Option<(i64, i64)> {
    let n = text.len();
    if (n != 4 && n != 5) || text[n - 3] != 58 {
        return None;
    }
    for i in 0..n {
        if i != n - 3 && !(48..=57).contains(&text[i]) {
            return None;
        }
    }
    let d = |i: usize| text[i] - 48;
    let h = if n == 4 { d(0) } else { 10 * d(0) + d(1) };
    let m = 10 * d(n - 2) + d(n - 1);
    Some((h, m))
}
