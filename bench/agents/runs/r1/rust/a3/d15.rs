pub fn kth_smallest(a: &[i64], k: i64) -> i64 {
    let mut v = a.to_vec();
    v.sort_unstable();
    v[(k - 1) as usize]
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(kth_smallest(&[2, 1, 2], 3), 2);
        assert_eq!(kth_smallest(&[2, 1, 2], 1), 1);
        assert_eq!(kth_smallest(&[2, 1, 2], 2), 2);
        assert_eq!(kth_smallest(&[-1_000_000_000], 1), -1_000_000_000);
        assert_eq!(kth_smallest(&[5, -3, 9, 0], 4), 9);
    }
}
