pub fn min_raggedness(lens: &[i64], width: i64) -> i64 {
    let n = lens.len();
    if n == 0 {
        return 0;
    }
    if lens.iter().any(|&l| l > width) {
        return -1;
    }
    const INF: i64 = i64::MAX / 4;
    // dp[i] = min cost to lay out words i..n
    let mut dp = vec![INF; n + 1];
    dp[n] = 0;
    for i in (0..n).rev() {
        let mut len: i64 = -1;
        for j in i..n {
            len += lens[j] + 1;
            if len > width {
                break;
            }
            let cost = if j == n - 1 {
                0
            } else {
                let slack = width - len;
                if dp[j + 1] >= INF {
                    continue;
                }
                slack * slack + dp[j + 1]
            };
            if cost < dp[i] {
                dp[i] = cost;
            }
        }
    }
    dp[0]
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(lens: &[i64], width: i64) -> i64 {
        let n = lens.len();
        if n == 0 { return 0; }
        if lens.iter().any(|&l| l > width) { return -1; }
        let mut best = i64::MAX;
        for mask in 0u32..(1u32 << (n - 1)) {
            // bit i set => break after word i
            let mut cost = 0i64;
            let mut len = -1i64;
            let mut ok = true;
            for i in 0..n {
                len += lens[i] + 1;
                let brk = i == n - 1 || (mask >> i) & 1 == 1;
                if brk {
                    if len > width { ok = false; break; }
                    if i != n - 1 { cost += (width - len) * (width - len); }
                    len = -1;
                }
            }
            if ok && cost < best { best = cost; }
        }
        best
    }
    #[test]
    fn t() {
        assert_eq!(min_raggedness(&[], 5), 0);
        assert_eq!(min_raggedness(&[6], 5), -1);
        assert_eq!(min_raggedness(&[5], 5), 0);
        assert_eq!(min_raggedness(&[3, 2, 2, 5], 6), brute(&[3, 2, 2, 5], 6));
        let mut seed: u64 = 12345;
        let mut rnd = |m: u64| { seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); (seed >> 33) % m };
        for _ in 0..3000 {
            let n = rnd(12) as usize;
            let w = rnd(20) as i64 + 1;
            let lens: Vec<i64> = (0..n).map(|_| rnd(10) as i64 + 1).collect();
            assert_eq!(min_raggedness(&lens, w), brute(&lens, w), "{:?} {}", lens, w);
        }
        let big = vec![100i64; 60];
        assert_eq!(min_raggedness(&big, 200), 100 * 100 * 59);
        let one = vec![1i64; 60];
        let _ = min_raggedness(&one, 200);
    }
}
