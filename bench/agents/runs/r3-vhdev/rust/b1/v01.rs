// Task v01: cron_next

const MAX_T: i64 = 52_595_999;

fn parse_num(tok: &[u8]) -> Option<i64> {
    if tok.is_empty() || !tok.iter().all(|c| c.is_ascii_digit()) {
        return None;
    }
    let mut v: i64 = 0;
    for &c in tok {
        v = v * 10 + (c - b'0') as i64;
        if v > 1_000_000_000 {
            v = 1_000_000_000; // saturate; any such value is out of every range
        }
    }
    Some(v)
}

const MONTHS: [&str; 12] = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
];
const DOWS: [&str; 7] = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];

// field: 0 minute, 1 hour, 2 dom, 3 month, 4 dow
fn field_bounds(field: usize) -> (i64, i64) {
    match field {
        0 => (0, 59),
        1 => (0, 23),
        2 => (1, 31),
        3 => (1, 12),
        _ => (0, 6),
    }
}

// Parse a V or W value: digits in range (0-7 for dow), or a name in its field.
fn parse_value(tok: &[u8], field: usize) -> Option<i64> {
    let (lo, hi) = field_bounds(field);
    let hi_v = if field == 4 { 7 } else { hi };
    if let Some(v) = parse_num(tok) {
        if v >= lo && v <= hi_v {
            return Some(v);
        }
        return None;
    }
    if field == 3 {
        for (i, n) in MONTHS.iter().enumerate() {
            if tok == n.as_bytes() {
                return Some(i as i64 + 1);
            }
        }
    }
    if field == 4 {
        for (i, n) in DOWS.iter().enumerate() {
            if tok == n.as_bytes() {
                return Some(i as i64);
            }
        }
    }
    None
}

fn parse_item(item: &[u8], field: usize, set: &mut [bool]) -> Option<()> {
    if item.is_empty() {
        return None;
    }
    let (lo, hi) = field_bounds(field);
    let slashes = item.iter().filter(|&&c| c == b'/').count();
    if slashes > 1 {
        return None;
    }
    let (base, step): (&[u8], i64) = if slashes == 1 {
        let p = item.iter().position(|&c| c == b'/').unwrap();
        let n = parse_num(&item[p + 1..])?;
        if n < 1 {
            return None;
        }
        (&item[..p], n)
    } else {
        (item, 1)
    };
    let (a, b): (i64, i64);
    if base == b"*" {
        a = lo;
        b = hi;
    } else {
        let dashes = base.iter().filter(|&&c| c == b'-').count();
        if dashes > 1 {
            return None;
        }
        if dashes == 1 {
            let p = base.iter().position(|&c| c == b'-').unwrap();
            let v = parse_value(&base[..p], field)?;
            let w = parse_value(&base[p + 1..], field)?;
            if v > w {
                return None;
            }
            a = v;
            b = w;
        } else {
            let v = parse_value(base, field)?;
            if slashes == 1 {
                // V/N == V-max/N; V must not exceed the field maximum.
                if v > hi {
                    return None;
                }
                a = v;
                b = hi;
            } else {
                a = v;
                b = v;
            }
        }
    }
    let mut x = a;
    while x <= b {
        let idx = if field == 4 && x == 7 { 0 } else { x };
        set[idx as usize] = true;
        x += step;
    }
    Some(())
}

struct Cron {
    sets: Vec<Vec<bool>>,
    star_dom: bool,
    star_dow: bool,
}

fn parse_expr(expr: &[i64]) -> Option<Cron> {
    let mut bytes = Vec::with_capacity(expr.len());
    for &c in expr {
        let ok = c == 32
            || (48..=57).contains(&c)
            || (65..=90).contains(&c)
            || c == b'*' as i64
            || c == b',' as i64
            || c == b'-' as i64
            || c == b'/' as i64;
        if !ok {
            return None;
        }
        bytes.push(c as u8);
    }
    let fields: Vec<&[u8]> = bytes
        .split(|&c| c == b' ')
        .filter(|f| !f.is_empty())
        .collect();
    if fields.len() != 5 {
        return None;
    }
    let mut sets = Vec::new();
    for (fi, f) in fields.iter().enumerate() {
        let mut set = vec![false; 64];
        for item in f.split(|&c| c == b',') {
            parse_item(item, fi, &mut set)?;
        }
        sets.push(set);
    }
    Some(Cron {
        sets,
        star_dom: fields[2][0] == b'*',
        star_dow: fields[4][0] == b'*',
    })
}

fn is_leap(y: i64) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

fn days_in_month(y: i64, m: i64) -> i64 {
    match m {
        1 | 3 | 5 | 7 | 8 | 10 | 12 => 31,
        4 | 6 | 9 | 11 => 30,
        _ => {
            if is_leap(y) {
                29
            } else {
                28
            }
        }
    }
}

pub fn cron_next(expr: &[i64], start: i64) -> i64 {
    let cron = match parse_expr(expr) {
        Some(c) => c,
        None => return -2,
    };
    let t0 = match start.checked_add(1) {
        Some(t) => t,
        None => return -1,
    };
    if t0 > MAX_T {
        return -1;
    }
    let t0 = t0.max(0);
    let day0 = t0 / 1440;
    let m0 = t0 % 1440;
    // minutes of day that match minute & hour fields, ascending
    let mut mods: Vec<i64> = Vec::new();
    for h in 0..24 {
        if !cron.sets[1][h] {
            continue;
        }
        for mi in 0..60 {
            if cron.sets[0][mi] {
                mods.push(h as i64 * 60 + mi as i64);
            }
        }
    }
    if mods.is_empty() {
        return -1;
    }
    let (y0, mo0, d0) = (2000i64, 1i64, 1i64);
    let (mut y, mut mo, mut d) = (y0, mo0, d0);
    let mut day: i64 = 0;
    let last_day = MAX_T / 1440;
    while day <= last_day {
        if day >= day0 {
            let dow = ((6 + day) % 7) as usize;
            let month_ok = cron.sets[3][mo as usize];
            let dom_ok = cron.sets[2][d as usize];
            let dow_ok = cron.sets[4][dow];
            let day_ok = if !cron.star_dom && !cron.star_dow {
                dom_ok || dow_ok
            } else {
                dom_ok && dow_ok
            };
            if month_ok && day_ok {
                let from = if day == day0 { m0 } else { 0 };
                for &md in &mods {
                    if md >= from {
                        let t = day * 1440 + md;
                        if t <= MAX_T {
                            return t;
                        }
                        return -1;
                    }
                }
            }
        }
        day += 1;
        d += 1;
        if d > days_in_month(y, mo) {
            d = 1;
            mo += 1;
            if mo > 12 {
                mo = 1;
                y += 1;
            }
        }
    }
    -1
}
