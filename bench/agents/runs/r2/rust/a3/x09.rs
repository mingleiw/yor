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

pub fn add_months(y: i64, m: i64, d: i64, k: i64) -> Vec<i64> {
    let total = y * 12 + (m - 1) + k;
    let ny = total.div_euclid(12);
    let nm = total.rem_euclid(12) + 1;
    if ny < 1 || ny > 9999 {
        return vec![0, 0, 0];
    }
    let nd = d.min(days_in_month(ny, nm));
    vec![ny, nm, nd]
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(add_months(2023, 12, 15, 1), vec![2024, 1, 15]);
        assert_eq!(add_months(2023, 1, 31, 1), vec![2023, 2, 28]);
        assert_eq!(add_months(2024, 1, 31, 1), vec![2024, 2, 29]);
        assert_eq!(add_months(1900, 1, 31, 1), vec![1900, 2, 28]);
        assert_eq!(add_months(2000, 3, 31, -1), vec![2000, 2, 29]);
        assert_eq!(add_months(2024, 1, 1, -1), vec![2023, 12, 1]);
        assert_eq!(add_months(1, 1, 1, -1), vec![0, 0, 0]);
        assert_eq!(add_months(9999, 12, 31, 1), vec![0, 0, 0]);
        assert_eq!(add_months(9999, 12, 31, 0), vec![9999, 12, 31]);
        assert_eq!(add_months(1, 1, 1, 1_000_000), vec![0, 0, 0]);
        assert_eq!(add_months(9999, 1, 1, -1_000_000), vec![0, 0, 0]);
        assert_eq!(add_months(2024, 5, 31, -12), vec![2023, 5, 31]);
        assert_eq!(add_months(2024, 2, 29, 12), vec![2025, 2, 28]);
        assert_eq!(add_months(2024, 2, 29, 48), vec![2028, 2, 29]);
        assert_eq!(add_months(2024, 3, 31, -13), vec![2023, 2, 28]);
    }
}
