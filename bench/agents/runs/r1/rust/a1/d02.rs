pub fn count_inversions(a: &[i64]) -> i64 {
    let mut count: i64 = 0;
    for i in 0..a.len() {
        for j in (i + 1)..a.len() {
            if a[i] > a[j] {
                count += 1;
            }
        }
    }
    count
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(count_inversions(&[]), 0);
        assert_eq!(count_inversions(&[1]), 0);
        assert_eq!(count_inversions(&[2, 1]), 1);
        assert_eq!(count_inversions(&[1, 1]), 0);
        assert_eq!(count_inversions(&[3, 2, 1]), 3);
        assert_eq!(count_inversions(&[1000000000, -1000000000, 0]), 2);
    }
}
