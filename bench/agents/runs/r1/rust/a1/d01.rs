pub fn second_largest(a: &[i64]) -> i64 {
    let max = match a.iter().copied().max() {
        Some(m) => m,
        None => return 0,
    };
    a.iter().copied().filter(|&x| x < max).max().unwrap_or(0)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(second_largest(&[]), 0);
        assert_eq!(second_largest(&[5]), 0);
        assert_eq!(second_largest(&[5, 5, 5]), 0);
        assert_eq!(second_largest(&[1, 2]), 1);
        assert_eq!(second_largest(&[3, 3, 2, 2, 1]), 2);
        assert_eq!(second_largest(&[1000000000, 1, 1000000000]), 1);
    }
}
