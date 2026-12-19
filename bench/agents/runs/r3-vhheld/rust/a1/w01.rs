use std::collections::HashSet;

fn days_from_civil(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let yoe = y - era * 400;
    let mp = (m + 9) % 12;
    let doy = (153 * mp + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146097 + doe - 719468
}

fn civil_from_days(z: i64) -> (i64, i64, i64) {
    let z = z + 719468;
    let era = if z >= 0 { z } else { z - 146096 } / 146097;
    let doe = z - era * 146097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    (if m <= 2 { y + 1 } else { y }, m, d)
}

fn is_leap(y: i64) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

fn dim(y: i64, m: i64) -> i64 {
    match m {
        1 | 3 | 5 | 7 | 8 | 10 | 12 => 31,
        4 | 6 | 9 | 11 => 30,
        2 => {
            if is_leap(y) {
                29
            } else {
                28
            }
        }
        _ => 0,
    }
}

// 0 = Saturday, 1 = Sunday, 2 = Monday, ..., 6 = Friday
fn weekday(day: i64) -> i64 {
    (day - days_from_civil(2000, 1, 1)).rem_euclid(7)
}

pub fn business_day(y: i64, m: i64, d: i64, n: i64, hol: &[i64]) -> Vec<i64> {
    // validate holidays
    let mut singles: Vec<(i64, i64, i64)> = Vec::new();
    let mut yearly: Vec<(i64, i64)> = Vec::new();
    for &h in hol {
        if h < 0 || h > 99_999_999 {
            return vec![-1, -1, -1];
        }
        let hy = h / 10000;
        let hm = (h / 100) % 100;
        let hd = h % 100;
        if hm < 1 || hm > 12 || hd < 1 {
            return vec![-1, -1, -1];
        }
        if hy >= 1 {
            if hd > dim(hy, hm) {
                return vec![-1, -1, -1];
            }
            singles.push((hy, hm, hd));
        } else {
            if hd > dim(2000, hm) {
                return vec![-1, -1, -1];
            }
            yearly.push((hm, hd));
        }
    }
    let min_day = days_from_civil(1, 1, 1);
    let max_day = days_from_civil(9999, 12, 31);
    let mut observed: HashSet<i64> = HashSet::new();
    let add = |day: i64, observed: &mut HashSet<i64>| {
        let w = weekday(day);
        let o = match w {
            0 => day - 1,
            1 => day + 1,
            _ => day,
        };
        if o >= min_day && o <= max_day {
            observed.insert(o);
        }
    };
    for &(hy, hm, hd) in &singles {
        add(days_from_civil(hy, hm, hd), &mut observed);
    }
    // window of years large enough for |n| <= 3000 business days
    let ylo = (y - 25).max(1);
    let yhi = (y + 25).min(9999);
    for &(hm, hd) in &yearly {
        for yy in ylo..=yhi {
            if hd <= dim(yy, hm) {
                add(days_from_civil(yy, hm, hd), &mut observed);
            }
        }
    }
    let is_bd = |day: i64| -> bool {
        let w = weekday(day);
        w >= 2 && !observed.contains(&day)
    };
    let mut cur = days_from_civil(y, m, d);
    if n == 0 {
        while !is_bd(cur) {
            cur += 1;
            if cur > max_day {
                return vec![0, 0, 0];
            }
        }
    } else {
        let step = if n > 0 { 1 } else { -1 };
        let mut left = n.abs();
        while left > 0 {
            cur += step;
            if cur < min_day || cur > max_day {
                return vec![0, 0, 0];
            }
            if is_bd(cur) {
                left -= 1;
            }
        }
    }
    let (ry, rm, rd) = civil_from_days(cur);
    vec![ry, rm, rd]
}
