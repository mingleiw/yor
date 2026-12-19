pub fn min_max_partition(a: &[i64], k: i64) -> i64 {
    let n = a.len();
    let k = k as usize;
    let mut pre = vec![0i64; n + 1];
    for i in 0..n {
        pre[i + 1] = pre[i] + a[i];
    }
    const INF: i64 = i64::MAX;
    // dp[j][i]: min over splits of first i elements into j parts of max part sum
    let mut dp = vec![INF; n + 1];
    for i in 1..=n {
        dp[i] = pre[i];
    }
    for j in 2..=k {
        let mut nd = vec![INF; n + 1];
        for i in j..=n {
            let mut best = INF;
            for p in (j - 1)..i {
                if dp[p] == INF {
                    continue;
                }
                let v = dp[p].max(pre[i] - pre[p]);
                if v < best {
                    best = v;
                }
            }
            nd[i] = best;
        }
        dp = nd;
    }
    dp[n]
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(a: &[i64], k: usize) -> i64 {
        let n = a.len();
        let mut best = i64::MAX;
        for mask in 0u32..(1 << (n - 1)) {
            if mask.count_ones() as usize != k - 1 { continue; }
            let mut mx = 0; let mut s = 0;
            for i in 0..n {
                s += a[i];
                if i == n - 1 || mask >> i & 1 == 1 { mx = mx.max(s); s = 0; }
            }
            best = best.min(mx);
        }
        best
    }
    #[test]
    fn t() {
        assert_eq!(min_max_partition(&[7, 2, 5, 10, 8], 2), 18);
        assert_eq!(min_max_partition(&[0], 1), 0);
        assert_eq!(min_max_partition(&[0, 0, 0], 3), 0);
        let big = vec![1_000_000_000_000i64; 60];
        assert_eq!(min_max_partition(&big, 1), 60_000_000_000_000);
        assert_eq!(min_max_partition(&big, 60), 1_000_000_000_000);
        assert_eq!(min_max_partition(&big, 7), 9_000_000_000_000);
        let mut s: u64 = 12345;
        for _ in 0..2000 {
            s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let n = (s >> 33) as usize % 10 + 1;
            let mut a = Vec::new();
            for _ in 0..n { s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); a.push(((s >> 33) % 20) as i64); }
            s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let k = (s >> 33) as usize % n + 1;
            assert_eq!(min_max_partition(&a, k as i64), brute(&a, k));
        }
    }
}
