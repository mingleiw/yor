fn pal_upto(n: i128) -> i128 {
    // number of palindromes in [0, n]
    if n < 0 {
        return 0;
    }
    if n < 10 {
        return n + 1;
    }
    let digits: Vec<u8> = n.to_string().bytes().map(|b| b - b'0').collect();
    let len = digits.len();
    let mut total: i128 = 10; // all 1-digit palindromes 0..9
    for l in 2..len {
        let half = (l + 1) / 2;
        total += 9 * 10i128.pow((half - 1) as u32);
    }
    let half = (len + 1) / 2;
    let mut h: i128 = 0;
    for &d in &digits[..half] {
        h = h * 10 + d as i128;
    }
    total += h - 10i128.pow((half - 1) as u32);
    // build palindrome from h
    let mut pal = digits[..half].to_vec();
    for i in (0..len / 2).rev() {
        pal.push(digits[i]);
    }
    let mut pv: i128 = 0;
    for &d in &pal {
        pv = pv * 10 + d as i128;
    }
    if pv <= n {
        total += 1;
    }
    total
}

pub fn palindrome_count(lo: i64, hi: i64) -> i64 {
    (pal_upto(hi as i128) - pal_upto(lo as i128 - 1)) as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn is_pal(x: i64) -> bool { let s = x.to_string(); s.chars().rev().collect::<String>() == s }
    #[test]
    fn t() {
        let mut pre = vec![0i64; 200001];
        for x in 0..200000i64 { pre[x as usize + 1] = pre[x as usize] + is_pal(x) as i64; }
        for hi in 0..200000i64 { assert_eq!(pal_upto(hi as i128) as i64, pre[hi as usize + 1], "{}", hi); }
        for lo in (0..3000i64).step_by(7) { for hi in (lo..3000).step_by(13) {
            assert_eq!(palindrome_count(lo, hi), pre[hi as usize + 1] - pre[lo as usize]);
        }}
        assert_eq!(palindrome_count(0, 0), 1);
        assert_eq!(palindrome_count(10, 10), 0);
        let e18 = 1_000_000_000_000_000_000i64;
        assert_eq!(palindrome_count(e18, e18), 0);
        assert_eq!(palindrome_count(e18 - 1, e18), 1);
        // count of palindromes <= 10^18: 10 + sum_{l=2}^{18} 9*10^(ceil(l/2)-1)
        let mut exp: i64 = 10; for l in 2..=18u32 { exp += 9 * 10i64.pow((l + 1) / 2 - 1); }
        assert_eq!(palindrome_count(0, e18), exp);
        // around boundaries random-ish
        for &x in &[999_999_999_999_999_999i64, 123_456_789_987_654_321, 900_000_000_000_000_009] {
            assert_eq!(palindrome_count(x, x), 1);
            assert_eq!(palindrome_count(x - 1, x - 1), is_pal(x - 1) as i64);
        }
    }
}
