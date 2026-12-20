/// Returns a copy of `avail` with `desks` fewer free desks in slots
/// `start .. start + length - 1`. Panics on any invalid call.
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
        panic!("reserve: avail has a negative entry");
    }
    // checked_add guards against wrap-around in release builds.
    let end = match start.checked_add(length) {
        Some(e) => e,
        None => panic!("reserve: range overflows"),
    };
    if end > avail.len() as i64 {
        panic!("reserve: range runs past the end of avail");
    }
    let (s, e) = (start as usize, end as usize);
    if avail[s..e].iter().any(|&a| a < desks) {
        panic!("reserve: not enough free desks in range");
    }
    let mut out = avail.to_vec();
    for slot in &mut out[s..e] {
        *slot -= desks; // cannot go negative: checked above
    }
    out
}

/// Returns every start slot, in increasing order, where `length` consecutive
/// slots each have at least `desks` free desks. Runs in O(len(avail)).
pub fn fits(avail: &[i64], length: i64, desks: i64) -> Vec<i64> {
    let mut starts = Vec::new();
    if length < 1 {
        return starts;
    }
    // run = number of consecutive qualifying slots ending at index i.
    let mut run: i64 = 0;
    for (i, &a) in avail.iter().enumerate() {
        if a >= desks {
            run += 1;
        } else {
            run = 0;
        }
        if run >= length {
            starts.push(i as i64 - length + 1);
        }
    }
    starts
}

/// Returns the slot for a time written `H:MM` or `HH:MM` whose minutes are a
/// multiple of 15, or -1 for anything else.
pub fn parse_time(text: &[i64]) -> i64 {
    fn digit(c: i64) -> Option<i64> {
        if (48..=57).contains(&c) {
            Some(c - 48)
        } else {
            None
        }
    }
    let colon = match text.len() {
        4 => 1,
        5 => 2,
        _ => return -1,
    };
    if text[colon] != 58 {
        return -1;
    }
    let mut hour = 0;
    for &c in &text[..colon] {
        match digit(c) {
            Some(d) => hour = hour * 10 + d,
            None => return -1,
        }
    }
    let (m1, m2) = match (digit(text[colon + 1]), digit(text[colon + 2])) {
        (Some(a), Some(b)) => (a, b),
        _ => return -1,
    };
    let minutes = m1 * 10 + m2;
    if hour > 23 || minutes > 59 || minutes % 15 != 0 {
        return -1;
    }
    4 * hour + minutes / 15
}

#[cfg(test)]
mod tests {
    use super::*;

    fn codes(s: &str) -> Vec<i64> {
        s.chars().map(|c| c as i64).collect()
    }

    #[test]
    fn reserve_examples() {
        let a = vec![3, 3, 3];
        assert_eq!(reserve(&a, 1, 2, 2), vec![3, 1, 1]);
        assert_eq!(a, vec![3, 3, 3]);
        assert_eq!(reserve(&[1], 0, 1, 1), vec![0]);
    }

    #[test]
    fn reserve_rejects_bad_calls() {
        use std::panic::catch_unwind;
        assert!(catch_unwind(|| reserve(&[3, 3], 0, 1, 0)).is_err());
        assert!(catch_unwind(|| reserve(&[3, 3], 0, 0, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[3, 3], -1, 1, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[3, 3], 1, 2, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[3, 1], 0, 2, 2)).is_err());
        assert!(catch_unwind(|| reserve(&[3, -1], 0, 1, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[3, 3], 1, i64::MAX, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[3, 3], i64::MAX, 1, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[], 0, 1, 1)).is_err());
    }

    #[test]
    fn fits_examples() {
        assert_eq!(fits(&[2, 0, 5, 5, 1], 2, 1), vec![2, 3]);
        assert_eq!(fits(&[3, 3, 3], 2, 3), vec![0, 1]);
        assert_eq!(fits(&[], 1, 1), Vec::<i64>::new());
        assert_eq!(fits(&[3, 3, 3], 4, 1), Vec::<i64>::new());
        assert_eq!(fits(&[3, 3, 3], i64::MAX, 1), Vec::<i64>::new());
        assert_eq!(fits(&[3, 3, 3], 3, 1), vec![0]);
        assert_eq!(fits(&[1, 2, 1], 1, 2), vec![1]);
    }

    #[test]
    fn fits_long_is_fast() {
        let a = vec![5i64; 200_000];
        let r = fits(&a, 100_000, 1);
        assert_eq!(r.len(), 100_001);
        assert_eq!(r[0], 0);
    }

    #[test]
    fn parse_time_examples() {
        assert_eq!(parse_time(&codes("9:30")), 38);
        assert_eq!(parse_time(&[57, 58, 51, 48]), 38);
        assert_eq!(parse_time(&codes("09:30")), 38);
        assert_eq!(parse_time(&codes("23:45")), 95);
        assert_eq!(parse_time(&codes("0:00")), 0);
        assert_eq!(parse_time(&codes("00:15")), 1);
        assert_eq!(parse_time(&codes("9:20")), -1);
        assert_eq!(parse_time(&codes("24:00")), -1);
        assert_eq!(parse_time(&codes("9:3")), -1);
        assert_eq!(parse_time(&codes("9:60")), -1);
        assert_eq!(parse_time(&codes("9:75")), -1);
        assert_eq!(parse_time(&codes("009:30")), -1);
        assert_eq!(parse_time(&codes(" 9:30")), -1);
        assert_eq!(parse_time(&codes("9.30")), -1);
        assert_eq!(parse_time(&codes("")), -1);
        assert_eq!(parse_time(&[i64::MAX, 58, 51, 48]), -1);
        assert_eq!(parse_time(&[i64::MIN, 57, 58, 51, 48]), -1);
        assert_eq!(parse_time(&[57 + (1 << 32), 58, 51, 48]), -1);
    }
}
