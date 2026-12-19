// Task w01: business_day

fn w01_is_leap(y: i64) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

fn w01_dim(y: i64, m: i64) -> i64 {
    match m {
        1 | 3 | 5 | 7 | 8 | 10 | 12 => 31,
        4 | 6 | 9 | 11 => 30,
        2 => {
            if w01_is_leap(y) {
                29
            } else {
                28
            }
        }
        _ => 0,
    }
}

fn w01_valid_date(y: i64, m: i64, d: i64) -> bool {
    (1..=9999).contains(&y) && (1..=12).contains(&m) && d >= 1 && d <= w01_dim(y, m)
}

// Days since 1970-01-01 (Howard Hinnant's days_from_civil).
fn w01_days_from_civil(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let yoe = y - era * 400;
    let mp = (m + 9) % 12;
    let doy = (153 * mp + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146097 + doe - 719468
}

fn w01_civil_from_days(z: i64) -> (i64, i64, i64) {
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

// 0 = Monday ... 6 = Sunday
fn w01_weekday(z: i64) -> i64 {
    // 1970-01-01 was a Thursday (3).
    (z + 3).rem_euclid(7)
}

struct W01Hol {
    single: Vec<i64>,       // day numbers
    yearly: Vec<(i64, i64)>, // (month, day)
}

impl W01Hol {
    fn is_holiday(&self, z: i64, lo: i64, hi: i64) -> bool {
        if z < lo || z > hi {
            return false;
        }
        if self.single.contains(&z) {
            return true;
        }
        if self.yearly.is_empty() {
            return false;
        }
        let (_, m, d) = w01_civil_from_days(z);
        self.yearly.iter().any(|&(hm, hd)| hm == m && hd == d)
    }
}

fn w01_is_business(z: i64, h: &W01Hol, lo: i64, hi: i64) -> bool {
    let wd = w01_weekday(z);
    if wd >= 5 {
        return false;
    }
    // Holiday on this weekday itself.
    if h.is_holiday(z, lo, hi) {
        return false;
    }
    // Friday: Saturday holiday observed here.
    if wd == 4 && h.is_holiday(z + 1, lo, hi) {
        return false;
    }
    // Monday: Sunday holiday observed here.
    if wd == 0 && h.is_holiday(z - 1, lo, hi) {
        return false;
    }
    true
}

pub fn business_day(y: i64, m: i64, d: i64, n: i64, hol: &[i64]) -> Vec<i64> {
    let mut single = Vec::new();
    let mut yearly = Vec::new();
    for &h in hol {
        if !(0..=99_999_999).contains(&h) {
            return vec![-1, -1, -1];
        }
        let hy = h / 10000;
        let hm = (h / 100) % 100;
        let hd = h % 100;
        if hy >= 1 {
            if !w01_valid_date(hy, hm, hd) {
                return vec![-1, -1, -1];
            }
            single.push(w01_days_from_civil(hy, hm, hd));
        } else {
            if !(1..=12).contains(&hm) || hd < 1 || hd > w01_dim(2000, hm) {
                return vec![-1, -1, -1];
            }
            yearly.push((hm, hd));
        }
    }
    let h = W01Hol { single, yearly };
    let lo = w01_days_from_civil(1, 1, 1);
    let hi = w01_days_from_civil(9999, 12, 31);
    let mut z = w01_days_from_civil(y, m, d);
    let out = |z: i64| {
        let (a, b, c) = w01_civil_from_days(z);
        vec![a, b, c]
    };
    if n == 0 {
        loop {
            if z > hi {
                return vec![0, 0, 0];
            }
            if w01_is_business(z, &h, lo, hi) {
                return out(z);
            }
            z += 1;
        }
    }
    let step = if n > 0 { 1 } else { -1 };
    let mut left = n.abs();
    while left > 0 {
        z += step;
        if z < lo || z > hi {
            return vec![0, 0, 0];
        }
        if w01_is_business(z, &h, lo, hi) {
            left -= 1;
        }
    }
    out(z)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn calendar() {
        let z = w01_days_from_civil(2000, 1, 1);
        assert_eq!(w01_weekday(z), 5); // Saturday
        let lo = w01_days_from_civil(1, 1, 1);
        assert_eq!(w01_weekday(lo), 0); // Monday (proleptic Gregorian)
        let hi = w01_days_from_civil(9999, 12, 31);
        for zz in lo..=hi {
            let (a, b, c) = w01_civil_from_days(zz);
            assert!(w01_valid_date(a, b, c));
            assert_eq!(w01_days_from_civil(a, b, c), zz);
        }
        assert_eq!(hi - lo + 1, 3652059);
    }

    #[test]
    fn basic() {
        // 2000-01-03 Monday
        assert_eq!(business_day(2000, 1, 1, 0, &[]), vec![2000, 1, 3]);
        assert_eq!(business_day(2000, 1, 3, 0, &[]), vec![2000, 1, 3]);
        assert_eq!(business_day(2000, 1, 3, 1, &[]), vec![2000, 1, 4]);
        assert_eq!(business_day(2000, 1, 3, 5, &[]), vec![2000, 1, 10]);
        assert_eq!(business_day(2000, 1, 3, -1, &[]), vec![1999, 12, 31]);
        assert_eq!(business_day(2000, 1, 1, -1, &[]), vec![1999, 12, 31]);
        // Saturday holiday 2000-01-01 observed Friday 1999-12-31
        assert_eq!(business_day(2000, 1, 3, -1, &[20000101]), vec![1999, 12, 30]);
        assert_eq!(business_day(2000, 1, 3, -1, &[101]), vec![1999, 12, 30]);
        // Sunday holiday 2000-01-02 observed Monday
        assert_eq!(business_day(2000, 1, 1, 0, &[20000102]), vec![2000, 1, 4]);
        // invalid
        assert_eq!(business_day(2000, 1, 1, 0, &[230]), vec![-1, -1, -1]);
        assert_eq!(business_day(2000, 1, 1, 0, &[229]), vec![2000, 1, 3]);
        assert_eq!(business_day(2000, 1, 1, 0, &[19000229]), vec![-1, -1, -1]);
        assert_eq!(business_day(2000, 1, 1, 0, &[20000229]), vec![2000, 1, 3]);
        assert_eq!(business_day(2000, 1, 1, 0, &[-1]), vec![-1, -1, -1]);
        assert_eq!(business_day(2000, 1, 1, 0, &[100000000]), vec![-1, -1, -1]);
        assert_eq!(business_day(2000, 1, 1, 0, &[1300]), vec![-1, -1, -1]);
        assert_eq!(business_day(2000, 1, 1, 0, &[0]), vec![-1, -1, -1]);
        assert_eq!(business_day(2000, 1, 1, 0, &[99991231]), vec![2000, 1, 3]);
        // bounds
        assert_eq!(business_day(1, 1, 1, -1, &[]), vec![0, 0, 0]);
        assert_eq!(business_day(1, 1, 1, 0, &[]), vec![1, 1, 1]);
        assert_eq!(business_day(1, 1, 1, 0, &[101]), vec![1, 1, 2]);
        // 9999-12-31 is a Friday
        let hi = w01_days_from_civil(9999, 12, 31);
        assert_eq!(w01_weekday(hi), 4);
        assert_eq!(business_day(9999, 12, 31, 0, &[]), vec![9999, 12, 31]);
        assert_eq!(business_day(9999, 12, 31, 1, &[]), vec![0, 0, 0]);
        assert_eq!(business_day(9999, 12, 31, 0, &[1231]), vec![0, 0, 0]);
        assert_eq!(business_day(9999, 12, 30, 1, &[]), vec![9999, 12, 31]);
        assert_eq!(business_day(9999, 12, 30, 1, &[1231]), vec![0, 0, 0]);
        // big n works
        let r = business_day(5000, 6, 15, 3000, &[101, 1225, 704, 229]);
        assert_eq!(r.len(), 3);
        let r2 = business_day(r[0], r[1], r[2], -3000, &[101, 1225, 704, 229]);
        assert!(r2 <= vec![5000, 6, 15]);
    }
}
