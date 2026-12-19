pub fn min_raggedness(lens: &[i64], width: i64) -> i64 {
    let n = lens.len();
    if n == 0 {
        return 0;
    }
    if lens.iter().any(|&l| l > width) {
        return -1;
    }
    // dp[i] = min cost for words i..n
    let mut dp = vec![i64::MAX; n + 1];
    dp[n] = 0;
    for i in (0..n).rev() {
        let mut len = -1i64;
        for j in i..n {
            len += lens[j] + 1;
            if len > width {
                break;
            }
            let cost = if j == n - 1 {
                0
            } else {
                let slack = width - len;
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
    #[test]
    fn t() {
        assert_eq!(min_raggedness(&[], 5), 0);
        assert_eq!(min_raggedness(&[6], 5), -1);
        assert_eq!(min_raggedness(&[5], 5), 0);
        assert_eq!(min_raggedness(&[3, 2, 2, 5], 6), 10); // "3 2"(1)->... check brute
        assert_eq!(min_raggedness(&[1, 1], 3), 0);
        assert_eq!(min_raggedness(&[1, 1], 2), 1);
    }
}
