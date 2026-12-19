fn is_leap(y: i64) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

fn month_len(y: i64, m: i64) -> i64 {
    match m {
        1 | 3 | 5 | 7 | 8 | 10 | 12 => 31,
        4 | 6 | 9 | 11 => 30,
        _ => if is_leap(y) { 29 } else { 28 },
    }
}

pub fn nth_weekday(y: i64, m: i64, n: i64, wd: i64) -> i64 {
    if !(1..=12).contains(&m) || n == 0 || !(-5..=5).contains(&n) || !(0..=6).contains(&wd) {
        return 0;
    }
    let p = y - 1;
    let mut days = 365 * p + p.div_euclid(4) - p.div_euclid(100) + p.div_euclid(400);
    for mm in 1..m {
        days += month_len(y, mm);
    }
    let first_wd = days.rem_euclid(7); // 0 = Monday (Jan 1, year 1)
    let len = month_len(y, m);
    let first = 1 + (wd - first_wd).rem_euclid(7);
    let d = if n > 0 {
        first + 7 * (n - 1)
    } else {
        let last_wd = (first_wd + len - 1).rem_euclid(7);
        let last = len - (last_wd - wd).rem_euclid(7);
        last - 7 * (-n - 1)
    };
    if d >= 1 && d <= len { d } else { 0 }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(nth_weekday(1, 1, 1, 0), 1);
        // Dec 19 2026 is a Saturday
        assert_eq!(nth_weekday(2026, 12, 3, 5), 19);
        // Thanksgiving 2026: 4th Thursday of Nov = Nov 26
        assert_eq!(nth_weekday(2026, 11, 4, 3), 26);
        // Memorial Day 2026: last Monday of May = May 25
        assert_eq!(nth_weekday(2026, 5, -1, 0), 25);
        // Feb 2024 leap: Feb 29 2024 was Thursday
        assert_eq!(nth_weekday(2024, 2, -1, 3), 29);
        assert_eq!(nth_weekday(2024, 2, 5, 3), 29);
        assert_eq!(nth_weekday(2024, 2, 5, 4), 0);
        assert_eq!(nth_weekday(2024, 2, -5, 3), 1);
        // Jan 1 2000 Saturday
        assert_eq!(nth_weekday(2000, 1, 1, 5), 1);
        // Dec 31 9999 is Friday
        assert_eq!(nth_weekday(9999, 12, -1, 4), 31);
        assert_eq!(nth_weekday(2026, 0, 1, 0), 0);
        assert_eq!(nth_weekday(2026, 13, 1, 0), 0);
        assert_eq!(nth_weekday(2026, 1, 0, 0), 0);
        assert_eq!(nth_weekday(2026, 1, 6, 0), 0);
        assert_eq!(nth_weekday(2026, 1, -6, 0), 0);
        assert_eq!(nth_weekday(2026, 1, 1, -1), 0);
        assert_eq!(nth_weekday(2026, 1, 1, 7), 0);
        // 1900 not leap: Feb 1900 has 28 days, Feb 1 1900 was Thursday
        assert_eq!(nth_weekday(1900, 2, 1, 3), 1);
        assert_eq!(nth_weekday(1900, 2, -1, 2), 28);
    }
}
