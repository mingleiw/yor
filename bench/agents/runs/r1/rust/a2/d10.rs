pub fn count_distinct_sorted(a: &[i64]) -> i64 {
    let mut count: i64 = 0;
    for i in 0..a.len() {
        if i == 0 || a[i] != a[i - 1] {
            count += 1;
        }
    }
    count
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(count_distinct_sorted(&[]), 0);
        assert_eq!(count_distinct_sorted(&[5]), 1);
        assert_eq!(count_distinct_sorted(&[1, 1, 1]), 1);
        assert_eq!(count_distinct_sorted(&[-3, -3, 0, 2, 2, 9]), 4);
    }
}
