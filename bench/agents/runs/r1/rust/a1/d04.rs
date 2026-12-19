pub fn mean_floor(a: &[i64]) -> i64 {
    if a.is_empty() {
        return 0;
    }
    let sum: i128 = a.iter().map(|&x| x as i128).sum();
    sum.div_euclid(a.len() as i128) as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(mean_floor(&[5]), 5);
        assert_eq!(mean_floor(&[1, 2]), 1);
        assert_eq!(mean_floor(&[-1, -2]), -2);
        assert_eq!(mean_floor(&[-1, 0]), -1);
        assert_eq!(mean_floor(&[i64::MAX, i64::MAX, i64::MAX]), i64::MAX);
        assert_eq!(mean_floor(&[i64::MIN; 50]), i64::MIN);
        assert_eq!(mean_floor(&[i64::MIN, i64::MAX]), -1);
        assert_eq!(mean_floor(&[-7, 0, 0]), -3);
    }
}
