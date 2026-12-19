fn parts_needed(a: &[i64], cap: i64) -> usize {
    let mut parts = 1usize;
    let mut cur: i64 = 0;
    for &x in a {
        if cur + x > cap {
            parts += 1;
            cur = x;
        } else {
            cur += x;
        }
    }
    parts
}

pub fn min_max_partition(a: &[i64], k: i64) -> i64 {
    if a.is_empty() {
        return 0;
    }
    let k = if k < 1 { 1usize } else { k as usize };
    let mut lo = *a.iter().max().unwrap();
    let mut hi: i64 = a.iter().sum();
    // Fewer than k parts can always be split further (len >= k, splitting never
    // increases the maximum), so feasibility is parts_needed <= k.
    while lo < hi {
        let mid = lo + (hi - lo) / 2;
        if parts_needed(a, mid) <= k {
            hi = mid;
        } else {
            lo = mid + 1;
        }
    }
    lo
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(a: &[i64], k: usize) -> i64 {
        // dp
        let n = a.len();
        let inf = i64::MAX;
        let mut dp = vec![vec![inf; k + 1]; n + 1];
        dp[0][0] = 0;
        for i in 1..=n {
            for j in 1..=k.min(i) {
                let mut s = 0;
                for p in (j - 1..i).rev() {
                    s += a[p];
                    if dp[p][j - 1] != inf {
                        dp[i][j] = dp[i][j].min(dp[p][j - 1].max(s));
                    }
                }
            }
        }
        dp[n][k]
    }
    #[test]
    fn t() {
        assert_eq!(min_max_partition(&[7, 2, 5, 10, 8], 2), 18);
        assert_eq!(min_max_partition(&[0, 0, 0], 3), 0);
        assert_eq!(min_max_partition(&[5], 1), 5);
        let big = vec![1_000_000_000_000i64; 60];
        assert_eq!(min_max_partition(&big, 1), 60_000_000_000_000);
        assert_eq!(min_max_partition(&big, 60), 1_000_000_000_000);
        let mut seed: u64 = 12345;
        for _ in 0..3000 {
            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let n = (seed >> 33) as usize % 9 + 1;
            let mut a = vec![];
            for _ in 0..n {
                seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                a.push(((seed >> 33) % 6) as i64);
            }
            for k in 1..=n {
                assert_eq!(min_max_partition(&a, k as i64), brute(&a, k), "{:?} {}", a, k);
            }
        }
    }
}
