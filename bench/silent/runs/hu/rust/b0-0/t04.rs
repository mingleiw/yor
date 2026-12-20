pub fn local_date_code(t: i64, offset: i64) -> i64 {
    let local = (t as i128) + (offset as i128) * 60;
    let days = local.div_euclid(86400) as i64;
    // Howard Hinnant's civil_from_days
    let z = days + 719468;
    let era = z.div_euclid(146097);
    let doe = z - era * 146097; // [0, 146096]
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; // [0, 399]
    let mut y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100); // [0, 365]
    let mp = (5 * doy + 2) / 153; // [0, 11]
    let d = doy - (153 * mp + 2) / 5 + 1; // [1, 31]
    let m = if mp < 10 { mp + 3 } else { mp - 9 }; // [1, 12]
    if m <= 2 {
        y += 1;
    }
    y * 10000 + m * 100 + d
}

#[cfg(test)]
mod tests {
    use super::*;
    fn leap(y: i64) -> bool { (y % 4 == 0 && y % 100 != 0) || y % 400 == 0 }
    #[test]
    fn t() {
        assert_eq!(local_date_code(0, 0), 19700101);
        assert_eq!(local_date_code(-1, 0), 19691231);
        assert_eq!(local_date_code(-62135596800, 0), 10101);
        assert_eq!(local_date_code(253402300799, 0), 99991231);
        assert_eq!(local_date_code(-62135596800 + 720 * 60, -720), 10101);
        assert_eq!(local_date_code(253402300799 - 840 * 60, 840), 99991231);
        assert_eq!(local_date_code(0, -15), 19691231);
        assert_eq!(local_date_code(86400 - 60 * 15, 15), 19700102);
        assert_eq!(local_date_code(1709164800, 0), 20240229);
        // sequential walk over all days
        let mut day: i64 = -719162; // 0001-01-01 relative to 1970
        let ml = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
        for y in 1i64..=9999 {
            for m in 1..=12i64 {
                let mut len = ml[(m - 1) as usize];
                if m == 2 && leap(y) { len = 29; }
                for d in 1..=len {
                    let code = y * 10000 + m * 100 + d;
                    assert_eq!(local_date_code(day * 86400, 0), code);
                    assert_eq!(local_date_code(day * 86400 + 86399, 0), code);
                    assert_eq!(local_date_code(day * 86400 + 3600, -60), code);
                    day += 1;
                }
            }
        }
    }
}
