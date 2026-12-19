fn is_leap(y: i64) -> bool {
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

fn days_in_month(y: i64, m: i64) -> i64 {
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

fn valid(y: i64, m: i64, d: i64) -> bool {
    (1..=9999).contains(&y) && (1..=12).contains(&m) && d >= 1 && d <= days_in_month(y, m)
}

// Days since a fixed epoch (proleptic Gregorian), Howard Hinnant's algorithm.
fn days_from_civil(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let yoe = y - era * 400;
    let mp = (m + 9) % 12;
    let doy = (153 * mp + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146097 + doe
}

pub fn days_between(y1: i64, m1: i64, d1: i64, y2: i64, m2: i64, d2: i64) -> Vec<i64> {
    if !valid(y1, m1, d1) || !valid(y2, m2, d2) {
        return vec![1, 0];
    }
    vec![0, days_from_civil(y2, m2, d2) - days_from_civil(y1, m1, d1)]
}

#[cfg(test)]
mod tests {
    use super::*;
    fn naive(y: i64, m: i64, d: i64) -> i64 {
        let mut n = 0;
        for yy in 1..y {
            n += if is_leap(yy) { 366 } else { 365 };
        }
        for mm in 1..m {
            n += days_in_month(y, mm);
        }
        n + d
    }
    #[test]
    fn t() {
        assert_eq!(days_between(2000, 1, 1, 2000, 1, 1), vec![0, 0]);
        assert_eq!(days_between(2000, 2, 28, 2000, 3, 1), vec![0, 2]);
        assert_eq!(days_between(1900, 2, 28, 1900, 3, 1), vec![0, 1]);
        assert_eq!(days_between(1900, 2, 29, 1900, 3, 1), vec![1, 0]);
        assert_eq!(days_between(2000, 0, 1, 1900, 3, 1), vec![1, 0]);
        assert_eq!(days_between(2000, 13, 1, 1900, 3, 1), vec![1, 0]);
        assert_eq!(days_between(2000, 1, 32, 1900, 3, 1), vec![1, 0]);
        assert_eq!(days_between(2000, 1, 0, 1900, 3, 1), vec![1, 0]);
        assert_eq!(days_between(2000, -1, 5, 1900, 3, 1), vec![1, 0]);
        assert_eq!(days_between(1970, 1, 1, 2000, 1, 1), vec![0, 10957]);
        assert_eq!(days_between(2000, 1, 1, 1970, 1, 1), vec![0, -10957]);
        let ds = [(1, 1, 1), (4, 2, 29), (100, 3, 1), (400, 2, 29), (1600, 12, 31), (9999, 12, 31), (2024, 7, 15), (1582, 10, 10)];
        for a in ds.iter() {
            for b in ds.iter() {
                assert_eq!(days_between(a.0, a.1, a.2, b.0, b.1, b.2), vec![0, naive(b.0, b.1, b.2) - naive(a.0, a.1, a.2)]);
            }
        }
        for y in [1i64, 2, 3, 4, 99, 100, 101, 399, 400, 401, 1999, 2000, 9999] {
            for m in 1..=12 {
                for d in [1, days_in_month(y, m)] {
                    assert_eq!(days_between(1, 1, 1, y, m, d), vec![0, naive(y, m, d) - 1]);
                }
            }
        }
    }
}
