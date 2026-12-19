fn is_leap(y: i64) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

fn day_of_year(y: i64, m: i64, d: i64) -> i64 {
    const CUM: [i64; 12] = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
    let mut doy = CUM[(m - 1) as usize] + d;
    if m > 2 && is_leap(y) {
        doy += 1;
    }
    doy
}

/// ISO weekday, Monday = 1 .. Sunday = 7. Valid for y >= 1 (0001-01-01 was a Monday).
fn weekday(y: i64, m: i64, d: i64) -> i64 {
    let py = y - 1;
    let days = 365 * py + py.div_euclid(4) - py.div_euclid(100) + py.div_euclid(400) + day_of_year(y, m, d) - 1;
    days.rem_euclid(7) + 1
}

fn weeks_in_year(y: i64) -> i64 {
    let jan1 = weekday(y, 1, 1);
    if jan1 == 4 || (jan1 == 3 && is_leap(y)) {
        53
    } else {
        52
    }
}

pub fn iso_week(y: i64, m: i64, d: i64) -> Vec<i64> {
    let doy = day_of_year(y, m, d);
    let wd = weekday(y, m, d);
    let w = (doy - wd + 10) / 7;
    if w < 1 {
        vec![y - 1, weeks_in_year(y - 1)]
    } else if w > weeks_in_year(y) {
        vec![y + 1, 1]
    } else {
        vec![y, w]
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(iso_week(1, 1, 1), vec![1, 1]);
        assert_eq!(iso_week(2005, 1, 1), vec![2004, 53]);
        assert_eq!(iso_week(2005, 1, 2), vec![2004, 53]);
        assert_eq!(iso_week(2005, 12, 31), vec![2005, 52]);
        assert_eq!(iso_week(2007, 1, 1), vec![2007, 1]);
        assert_eq!(iso_week(2007, 12, 30), vec![2007, 52]);
        assert_eq!(iso_week(2007, 12, 31), vec![2008, 1]);
        assert_eq!(iso_week(2008, 12, 29), vec![2009, 1]);
        assert_eq!(iso_week(2009, 12, 31), vec![2009, 53]);
        assert_eq!(iso_week(2010, 1, 3), vec![2009, 53]);
        assert_eq!(iso_week(2010, 1, 4), vec![2010, 1]);
        assert_eq!(iso_week(2020, 12, 31), vec![2020, 53]);
        assert_eq!(iso_week(2021, 1, 3), vec![2020, 53]);
        assert_eq!(iso_week(2026, 12, 19), vec![2026, 51]);
        assert_eq!(iso_week(2004, 12, 31), vec![2004, 53]);
        assert_eq!(weekday(2026, 12, 19), 6);
        assert_eq!(weekday(2000, 1, 1), 6);
    }
}
