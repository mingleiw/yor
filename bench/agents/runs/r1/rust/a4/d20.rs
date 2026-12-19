/// Number of leap years in 1..=n (n >= 0).
fn leaps_upto(n: i64) -> i64 {
    if n <= 0 {
        return 0;
    }
    n / 4 - n / 100 + n / 400
}

pub fn leap_count(y1: i64, y2: i64) -> i64 {
    if y2 <= y1 {
        return 0;
    }
    leaps_upto(y2 - 1) - leaps_upto(y1 - 1)
}
