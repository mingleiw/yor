pub fn count_in_range(a: &[i64], lo: i64, hi: i64) -> i64 {
    let mut c: i64 = 0;
    for &v in a {
        if lo <= v && v <= hi {
            c += 1;
        }
    }
    c
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        let a = [1, 2, 2, 3];
        assert_eq!(count_in_range(&a, 2, 2), 2);
        assert_eq!(count_in_range(&a, 0, 1), 1);
        assert_eq!(count_in_range(&a, 4, 9), 0);
        assert_eq!(count_in_range(&[], i64::MIN, i64::MAX), 0);
        let b = [i64::MIN, 0, i64::MAX];
        assert_eq!(count_in_range(&b, i64::MIN, i64::MAX), 3);
        assert_eq!(count_in_range(&b, 1, i64::MAX), 1);
        assert_eq!(count_in_range(&b, i64::MIN, i64::MIN), 1);
    }
}
