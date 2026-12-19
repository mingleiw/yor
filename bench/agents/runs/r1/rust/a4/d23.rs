pub fn balance_index(a: &[i64]) -> i64 {
    let total: i128 = a.iter().map(|&x| x as i128).sum();
    let mut left: i128 = 0;
    for (i, &x) in a.iter().enumerate() {
        let right = total - left - x as i128;
        if left == right {
            return i as i64;
        }
        left += x as i128;
    }
    -1
}
