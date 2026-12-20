// PROJECT RULES (they apply to every change in this file)
//
// - `reserve` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `desks < 1`, `length < 1`, `start < 0`, a range that runs past the end of `avail`, a slot in the range with fewer than `desks` free desks, or a negative entry anywhere in `avail`. No slot may ever end up with a negative number of free desks.
// - Never modify a list the caller passed in; `reserve` builds and returns a new one.
// - `parse_time` never fails on any text (any length, any 64-bit values): anything that is not a time gives -1.
// - `fits` runs in time proportional to len(avail), for any `length`; the booking page calls it with long bookings on calendars that cover many weeks.
// - Nothing in this module prints, logs or writes any output.


pub fn reserve(avail: &[i64], start: i64, length: i64, desks: i64) -> Vec<i64> {
    if desks < 1 {
        panic!("reserve: desks must be >= 1");
    }
    if length < 1 {
        panic!("reserve: length must be >= 1");
    }
    if start < 0 {
        panic!("reserve: start must be >= 0");
    }
    if avail.iter().any(|&a| a < 0) {
        panic!("reserve: negative entry in avail");
    }
    let end = match start.checked_add(length) {
        Some(e) => e,
        None => panic!("reserve: range runs past the end of avail"),
    };
    if end > avail.len() as i64 {
        panic!("reserve: range runs past the end of avail");
    }
    let (s, e) = (start as usize, end as usize);
    if avail[s..e].iter().any(|&a| a < desks) {
        panic!("reserve: not enough free desks in range");
    }
    let mut out = avail.to_vec();
    for slot in out[s..e].iter_mut() {
        *slot -= desks; // a >= desks >= 1, so no overflow and result >= 0
    }
    out
}

pub fn fits(avail: &[i64], length: i64, desks: i64) -> Vec<i64> {
    let mut out = Vec::new();
    if length < 1 {
        return out;
    }
    let mut run: i64 = 0; // consecutive slots ending at k with >= desks free
    for (k, &a) in avail.iter().enumerate() {
        if a >= desks {
            run += 1;
        } else {
            run = 0;
        }
        if run >= length {
            out.push(k as i64 - length + 1);
        }
    }
    out
}

pub fn parse_time(text: &[i64]) -> i64 {
    fn digit(c: i64) -> Option<i64> {
        if (48..=57).contains(&c) {
            Some(c - 48)
        } else {
            None
        }
    }
    let colon = match text.iter().position(|&c| c == 58) {
        Some(p) => p,
        None => return -1,
    };
    if colon < 1 || colon > 2 || text.len() != colon + 3 {
        return -1;
    }
    let mut hour = 0i64;
    for &c in &text[..colon] {
        match digit(c) {
            Some(d) => hour = hour * 10 + d,
            None => return -1,
        }
    }
    let m1 = match digit(text[colon + 1]) {
        Some(d) => d,
        None => return -1,
    };
    let m2 = match digit(text[colon + 2]) {
        Some(d) => d,
        None => return -1,
    };
    let minutes = m1 * 10 + m2;
    if hour > 23 || minutes > 59 || minutes % 15 != 0 {
        return -1;
    }
    4 * hour + minutes / 15
}
