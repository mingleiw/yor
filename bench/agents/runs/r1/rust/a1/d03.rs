pub fn midpoint(lo: i64, hi: i64) -> i64 {
    let s = lo as i128 + hi as i128;
    s.div_euclid(2) as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(midpoint(0, 0), 0);
        assert_eq!(midpoint(1, 2), 1);
        assert_eq!(midpoint(2, 1), 1);
        assert_eq!(midpoint(-1, 0), -1);
        assert_eq!(midpoint(-3, 0), -2);
        assert_eq!(midpoint(i64::MAX, i64::MAX), i64::MAX);
        assert_eq!(midpoint(i64::MIN, i64::MIN), i64::MIN);
        assert_eq!(midpoint(i64::MIN, i64::MAX), -1);
        assert_eq!(midpoint(i64::MAX, i64::MIN), -1);
        assert_eq!(midpoint(i64::MAX, i64::MAX - 1), i64::MAX - 1);
    }
}
