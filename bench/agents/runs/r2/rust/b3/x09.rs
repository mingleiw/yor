pub fn add_months(y: i64, m: i64, d: i64, k: i64) -> Vec<i64> {
    let total = y * 12 + (m - 1) + k;
    let ny = total.div_euclid(12);
    let nm = total.rem_euclid(12) + 1;
    if ny < 1 || ny > 9999 {
        return vec![0, 0, 0];
    }
    let leap = (ny % 4 == 0 && ny % 100 != 0) || ny % 400 == 0;
    let dim = match nm {
        1 | 3 | 5 | 7 | 8 | 10 | 12 => 31,
        4 | 6 | 9 | 11 => 30,
        _ => {
            if leap {
                29
            } else {
                28
            }
        }
    };
    vec![ny, nm, d.min(dim)]
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(add_months(2023, 12, 15, 1), vec![2024, 1, 15]);
        assert_eq!(add_months(2024, 1, 31, 1), vec![2024, 2, 29]);
        assert_eq!(add_months(2023, 1, 31, 1), vec![2023, 2, 28]);
        assert_eq!(add_months(1900, 3, 31, -1), vec![1900, 2, 28]);
        assert_eq!(add_months(2000, 3, 31, -1), vec![2000, 2, 29]);
        assert_eq!(add_months(1, 1, 1, -1), vec![0, 0, 0]);
        assert_eq!(add_months(9999, 12, 31, 1), vec![0, 0, 0]);
        assert_eq!(add_months(9999, 12, 31, 0), vec![9999, 12, 31]);
        assert_eq!(add_months(2024, 5, 31, -13), vec![2023, 4, 30]);
        assert_eq!(add_months(5000, 6, 1, -1000000), vec![0, 0, 0]);
        assert_eq!(add_months(1, 2, 28, -1), vec![1, 1, 28]);
    }
}
