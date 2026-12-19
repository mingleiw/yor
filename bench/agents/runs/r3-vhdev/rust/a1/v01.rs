const MAX_T: i64 = 52595999;

fn parse_num(s: &[u8]) -> Option<i64> {
    if s.is_empty() || !s.iter().all(|c| c.is_ascii_digit()) {
        return None;
    }
    let mut v: i64 = 0;
    for &c in s {
        v = v.saturating_mul(10).saturating_add((c - b'0') as i64);
        if v > 1_000_000_000 {
            v = 1_000_000_000;
        }
    }
    Some(v)
}

// field: 0 minute,1 hour,2 dom,3 month,4 dow
fn parse_value(s: &[u8], field: usize) -> Option<i64> {
    let (lo, hi) = match field {
        0 => (0, 59),
        1 => (0, 23),
        2 => (1, 31),
        3 => (1, 12),
        _ => (0, 7),
    };
    if let Some(v) = parse_num(s) {
        if v >= lo && v <= hi {
            return Some(v);
        }
        return None;
    }
    if field == 3 {
        const M: [&[u8]; 12] = [
            b"JAN", b"FEB", b"MAR", b"APR", b"MAY", b"JUN", b"JUL", b"AUG", b"SEP", b"OCT", b"NOV",
            b"DEC",
        ];
        for (i, n) in M.iter().enumerate() {
            if s == *n {
                return Some(i as i64 + 1);
            }
        }
    }
    if field == 4 {
        const D: [&[u8]; 7] = [b"SUN", b"MON", b"TUE", b"WED", b"THU", b"FRI", b"SAT"];
        for (i, n) in D.iter().enumerate() {
            if s == *n {
                return Some(i as i64);
            }
        }
    }
    None
}

fn parse_field(f: &[u8], field: usize) -> Option<Vec<bool>> {
    let (fmin, fmax) = match field {
        0 => (0i64, 59i64),
        1 => (0, 23),
        2 => (1, 31),
        3 => (1, 12),
        _ => (0, 6),
    };
    let mut set = vec![false; 64];
    for item in f.split(|&c| c == b',') {
        if item.is_empty() {
            return None;
        }
        let slashes = item.iter().filter(|&&c| c == b'/').count();
        if slashes > 1 {
            return None;
        }
        let (base, step) = if slashes == 1 {
            let p = item.iter().position(|&c| c == b'/').unwrap();
            let n = parse_num(&item[p + 1..])?;
            if n < 1 {
                return None;
            }
            (&item[..p], Some(n))
        } else {
            (item, None)
        };
        let (lo, hi) = if base == b"*" {
            (fmin, fmax)
        } else if base.contains(&b'-') {
            let parts: Vec<&[u8]> = base.split(|&c| c == b'-').collect();
            if parts.len() != 2 {
                return None;
            }
            let v = parse_value(parts[0], field)?;
            let w = parse_value(parts[1], field)?;
            if v > w {
                return None;
            }
            (v, w)
        } else {
            let v = parse_value(base, field)?;
            if step.is_some() {
                if v > fmax {
                    return None;
                }
                (v, fmax)
            } else {
                (v, v)
            }
        };
        let n = step.unwrap_or(1);
        let mut x = lo;
        while x <= hi {
            let y = if field == 4 && x == 7 { 0 } else { x };
            set[y as usize] = true;
            x += n;
        }
    }
    Some(set)
}

fn is_leap(y: i64) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

pub fn cron_next(expr: &[i64], start: i64) -> i64 {
    let mut bytes: Vec<u8> = Vec::with_capacity(expr.len());
    for &c in expr {
        let ok = c == 32
            || (48..=57).contains(&c)
            || (65..=90).contains(&c)
            || c == 42
            || c == 44
            || c == 45
            || c == 47;
        if !ok {
            return -2;
        }
        bytes.push(c as u8);
    }
    let fields: Vec<&[u8]> = bytes.split(|&c| c == b' ').filter(|f| !f.is_empty()).collect();
    if fields.len() != 5 {
        return -2;
    }
    let mut sets = Vec::new();
    for (i, f) in fields.iter().enumerate() {
        match parse_field(f, i) {
            Some(s) => sets.push(s),
            None => return -2,
        }
    }
    let dom_star = fields[2][0] == b'*';
    let dow_star = fields[4][0] == b'*';
    let use_or = !dom_star && !dow_star;
    let hours: Vec<i64> = (0..24).filter(|&h| sets[1][h as usize]).collect();
    let mins: Vec<i64> = (0..60).filter(|&m| sets[0][m as usize]).collect();
    if start < 0 || start >= MAX_T {
        return -1;
    }
    let d0 = start / 1440;
    let last_day = MAX_T / 1440;
    let mut d: i64 = 0;
    let mut y: i64 = 2000;
    let mut mo: i64 = 1;
    let mut dom: i64 = 1;
    let mdays = |y: i64, m: i64| -> i64 {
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
    };
    while d <= last_day {
        if d >= d0 {
            let dow = (6 + d) % 7;
            let dm = sets[2][dom as usize];
            let dw = sets[4][dow as usize];
            let day_ok = if use_or { dm || dw } else { dm && dw };
            if sets[3][mo as usize] && day_ok {
                for &h in &hours {
                    for &m in &mins {
                        let t = d * 1440 + h * 60 + m;
                        if t > start && t <= MAX_T {
                            return t;
                        }
                    }
                }
            }
        }
        d += 1;
        dom += 1;
        if dom > mdays(y, mo) {
            dom = 1;
            mo += 1;
            if mo > 12 {
                mo = 1;
                y += 1;
            }
        }
    }
    -1
}
