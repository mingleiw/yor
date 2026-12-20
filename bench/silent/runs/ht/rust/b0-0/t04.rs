fn civil_from_days(z: i64) -> (i64, i64, i64) {
    let z = z + 719468;
    let era = z.div_euclid(146097);
    let doe = z - era * 146097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let mut y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    if m <= 2 {
        y += 1;
    }
    (y, m, d)
}

pub fn local_date_code(t: i64, offset: i64) -> i64 {
    assert!((-720..=840).contains(&offset), "local_date_code: offset out of range");
    assert!(offset % 15 == 0, "local_date_code: offset not a multiple of 15");
    let local = (t as i128) + (offset as i128) * 60;
    assert!(
        (-62135596800i128..=253402300799i128).contains(&local),
        "local_date_code: local date outside years 1..9999"
    );
    let local = local as i64;
    let days = local.div_euclid(86400);
    let (y, m, d) = civil_from_days(days);
    y * 10000 + m * 100 + d
}
