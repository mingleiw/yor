pub fn kth_permutation(n: i64, k: i64) -> Vec<i64> {
    if n <= 0 {
        return Vec::new();
    }
    let n = n as usize;
    // fact[i] = i!
    let mut fact = vec![1u64; n + 1];
    for i in 1..=n {
        fact[i] = fact[i - 1] * i as u64;
    }
    let mut avail: Vec<i64> = (1..=n as i64).collect();
    let mut k = if k < 0 { 0u64 } else { k as u64 };
    let mut res = Vec::with_capacity(n);
    for i in (0..n).rev() {
        let f = fact[i];
        let idx = (k / f) as usize;
        let idx = idx.min(avail.len() - 1);
        k -= idx as u64 * f;
        res.push(avail.remove(idx));
    }
    res
}
