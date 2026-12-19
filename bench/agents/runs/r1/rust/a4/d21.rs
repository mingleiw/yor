pub fn three_sum_count(a: &[i64], t: i64) -> i64 {
    let n = a.len();
    let mut count: i64 = 0;
    for i in 0..n {
        for j in (i + 1)..n {
            for k in (j + 1)..n {
                let s = a[i] as i128 + a[j] as i128 + a[k] as i128;
                if s == t as i128 {
                    count += 1;
                }
            }
        }
    }
    count
}
