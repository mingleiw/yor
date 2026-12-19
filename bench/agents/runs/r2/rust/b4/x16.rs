fn is_leap(y: i64) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

fn days_from_civil(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = y.div_euclid(400);
    let yoe = y - era * 400;
    let mp = (m + 9) % 12;
    let doy = (153 * mp + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146097 + doe - 719468
}

// ISO weekday: Monday = 1 .. Sunday = 7
fn weekday(y: i64, m: i64, d: i64) -> i64 {
    // 1970-01-01 was a Thursday (4)
    (days_from_civil(y, m, d) + 3).rem_euclid(7) + 1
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
    let doy = days_from_civil(y, m, d) - days_from_civil(y, 1, 1) + 1;
    let wd = weekday(y, m, d);
    let w = (doy - wd + 10).div_euclid(7);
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
    // brute force: walk days from 0001-01-01 (Monday, ISO 0001-W01)
    #[test]
    fn brute() {
        assert_eq!(weekday(1, 1, 1), 1);
        assert_eq!(iso_week(2005, 1, 1), vec![2004, 53]);
        assert_eq!(iso_week(2008, 12, 29), vec![2009, 1]);
        assert_eq!(iso_week(2010, 1, 3), vec![2009, 53]);
        assert_eq!(iso_week(2020, 12, 31), vec![2020, 53]);
        assert_eq!(iso_week(2021, 1, 1), vec![2020, 53]);
        let mdays = |y: i64, m: i64| -> i64 {
            match m { 2 => if is_leap(y) { 29 } else { 28 }, 4 | 6 | 9 | 11 => 30, _ => 31 }
        };
        let (mut iy, mut iw, mut dow) = (1i64, 1i64, 1i64);
        for y in 1..=9999 {
            for m in 1..=12 {
                for d in 1..=mdays(y, m) {
                    if dow == 1 && !(y == 1 && m == 1 && d == 1) {
                        // new week: does it belong to a new ISO year? week of Thursday = this +3 days
                        // compute: Thursday's year
                        let mut ty = y; let mut tm = m; let mut td = d + 3;
                        if td > mdays(ty, tm) { td -= mdays(ty, tm); tm += 1; if tm > 12 { tm = 1; ty += 1; } }
                        let _ = td; let _ = tm;
                        if ty != iy { iy = ty; iw = 1; } else { iw += 1; }
                    }
                    assert_eq!(iso_week(y, m, d), vec![iy, iw], "{}-{}-{}", y, m, d);
                    dow = dow % 7 + 1;
                }
            }
        }
    }
}
