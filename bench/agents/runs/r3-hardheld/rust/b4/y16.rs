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

/// Weekday (0 = Monday) of day 1 of month m in year y.
fn first_weekday(y: i64, m: i64) -> i64 {
    let py = y - 1;
    let mut days = py * 365 + py / 4 - py / 100 + py / 400;
    for mm in 1..m {
        days += days_in_month(y, mm);
    }
    days.rem_euclid(7)
}

pub fn nth_weekday(y: i64, m: i64, n: i64, wd: i64) -> i64 {
    if !(1..=12).contains(&m) || n == 0 || !(-5..=5).contains(&n) || !(0..=6).contains(&wd) {
        return 0;
    }
    if !(1..=9999).contains(&y) {
        return 0;
    }
    let dim = days_in_month(y, m);
    let f = first_weekday(y, m);
    let first = 1 + (wd - f).rem_euclid(7);
    let count = (dim - first) / 7 + 1;
    if n > 0 {
        if n > count {
            0
        } else {
            first + (n - 1) * 7
        }
    } else {
        let k = -n;
        if k > count {
            0
        } else {
            let last = first + (count - 1) * 7;
            last - (k - 1) * 7
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(first_weekday(1, 1), 0);
        // 2024-01-01 Monday; 2026-12-19 Saturday
        assert_eq!(first_weekday(2024, 1), 0);
        assert_eq!(first_weekday(2026, 12), 1); // Dec 1 2026 is Tuesday
        assert_eq!(first_weekday(2000, 1), 5); // Saturday
        // Thanksgiving 2026: 4th Thursday of Nov = 26
        assert_eq!(nth_weekday(2026, 11, 4, 3), 26);
        // Memorial Day 2026: last Monday of May = 25
        assert_eq!(nth_weekday(2026, 5, -1, 0), 25);
        // Feb 2024 has 5 Thursdays (1,8,15,22,29)
        assert_eq!(nth_weekday(2024, 2, 5, 3), 29);
        assert_eq!(nth_weekday(2024, 2, -5, 3), 1);
        assert_eq!(nth_weekday(2023, 2, 5, 3), 0);
        assert_eq!(nth_weekday(2024, 0, 1, 0), 0);
        assert_eq!(nth_weekday(2024, 13, 1, 0), 0);
        assert_eq!(nth_weekday(2024, 1, 0, 0), 0);
        assert_eq!(nth_weekday(2024, 1, 6, 0), 0);
        assert_eq!(nth_weekday(2024, 1, -6, 0), 0);
        assert_eq!(nth_weekday(2024, 1, 1, 7), 0);
        assert_eq!(nth_weekday(2024, 1, 1, -1), 0);
        assert_eq!(nth_weekday(9999, 12, -1, 4), 31); // 9999-12-31 is Friday
        assert_eq!(nth_weekday(1, 1, 1, 0), 1);
    }
}
