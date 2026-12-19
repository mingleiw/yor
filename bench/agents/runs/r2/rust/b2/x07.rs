pub fn kth_permutation(n: i64, k: i64) -> Vec<i64> {
    if n <= 0 {
        return Vec::new();
    }
    let n = n as usize;
    let mut fact = vec![1i64; n + 1];
    for i in 1..=n {
        fact[i] = fact[i - 1] * i as i64;
    }
    let mut avail: Vec<i64> = (1..=n as i64).collect();
    let mut k = k;
    let mut out = Vec::with_capacity(n);
    for i in (0..n).rev() {
        let f = fact[i];
        let idx = (k / f) as usize;
        k %= f;
        out.push(avail.remove(idx));
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(kth_permutation(0, 0), Vec::<i64>::new());
        assert_eq!(kth_permutation(1, 0), vec![1]);
        assert_eq!(kth_permutation(3, 3), vec![2, 3, 1]);
        assert_eq!(kth_permutation(3, 5), vec![3, 2, 1]);
        assert_eq!(kth_permutation(20, 0), (1..=20).collect::<Vec<i64>>());
        assert_eq!(kth_permutation(20, 2432902008176640000 - 1), (1..=20).rev().collect::<Vec<i64>>());
    }
}
