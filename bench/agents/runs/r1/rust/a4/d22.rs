pub fn sorted_squares(a: &[i64]) -> Vec<i64> {
    let mut v: Vec<i64> = a
        .iter()
        .map(|&x| {
            let u = x.unsigned_abs();
            (u * u) as i64
        })
        .collect();
    v.sort_unstable();
    v
}
