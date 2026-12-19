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

// Days since a fixed epoch (proleptic Gregorian), for valid dates only.
fn day_number(y: i64, m: i64, d: i64) -> i64 {
    let py = y - 1;
    let mut n = py * 365 + py / 4 - py / 100 + py / 400;
    for mm in 1..m {
        n += days_in_month(y, mm);
    }
    n + d - 1
}

pub fn days_between(y1: i64, m1: i64, d1: i64, y2: i64, m2: i64, d2: i64) -> Vec<i64> {
    if !valid(y1, m1, d1) || !valid(y2, m2, d2) {
        return vec![1, 0];
    }
    vec![0, day_number(y2, m2, d2) - day_number(y1, m1, d1)]
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(days_between(2000, 1, 1, 2000, 1, 1), vec![0, 0]);
        assert_eq!(days_between(2000, 1, 1, 2001, 1, 1), vec![0, 366]);
        assert_eq!(days_between(1900, 1, 1, 1901, 1, 1), vec![0, 365]);
        assert_eq!(days_between(1970, 1, 1, 2000, 1, 1), vec![0, 10957]);
        assert_eq!(days_between(2000, 3, 1, 2000, 2, 29), vec![0, -1]);
        assert_eq!(days_between(1900, 2, 29, 2000, 1, 1), vec![1, 0]);
        assert_eq!(days_between(2000, 2, 29, 2000, 13, 1), vec![1, 0]);
        assert_eq!(days_between(2000, 0, 1, 2000, 1, 1), vec![1, 0]);
        assert_eq!(days_between(2000, 1, 0, 2000, 1, 1), vec![1, 0]);
        assert_eq!(days_between(2000, 1, 32, 2000, 1, 1), vec![1, 0]);
        assert_eq!(days_between(2000, -1, 3, 2000, 1, 1), vec![1, 0]);
        assert_eq!(days_between(1, 1, 1, 9999, 12, 31), vec![0, 3652058]);
        // cross-check vs brute force day stepping
        let (mut y, mut m, mut d) = (1i64, 1i64, 1i64);
        let mut c = 0i64;
        while y < 2500 {
            assert_eq!(days_between(1, 1, 1, y, m, d), vec![0, c]);
            d += 1;
            if d > days_in_month(y, m) { d = 1; m += 1; if m > 12 { m = 1; y += 1; } }
            c += 1;
        }
    }
}
