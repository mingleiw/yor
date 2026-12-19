pub fn digit_sum(n: i64, b: i64) -> i64 {
    let mut n = n;
    let mut s: i64 = 0;
    while n > 0 {
        s += n % b;
        n /= b;
    }
    s
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(digit_sum(0, 2), 0);
        assert_eq!(digit_sum(0, 36), 0);
        assert_eq!(digit_sum(7, 2), 3);
        assert_eq!(digit_sum(1234, 10), 10);
        assert_eq!(digit_sum(35, 36), 35);
        assert_eq!(digit_sum(36, 36), 1);
        assert_eq!(digit_sum(255, 16), 30);
        assert_eq!(digit_sum(1_000_000_000_000_000_000, 10), 1);
        assert_eq!(digit_sum(999_999_999_999_999_999, 10), 162);
    }
}
