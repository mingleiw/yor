fn count_upto(n: i128) -> i128 {
    // number of palindromes x with 0 <= x <= n
    if n < 0 {
        return 0;
    }
    if n < 10 {
        return n + 1;
    }
    let digits: Vec<u8> = n.to_string().bytes().map(|b| b - b'0').collect();
    let len = digits.len();
    let mut total: i128 = 10; // length 1: 0..9
    for l in 2..len {
        let h = (l + 1) / 2;
        total += 9 * 10i128.pow((h - 1) as u32);
    }
    let h = (len + 1) / 2;
    let mut prefix: i128 = 0;
    for &d in &digits[..h] {
        prefix = prefix * 10 + d as i128;
    }
    total += prefix - 10i128.pow((h - 1) as u32);
    // build palindrome from prefix
    let mut pal = digits[..h].to_vec();
    for i in (0..len / 2).rev() {
        pal.push(digits[i]);
    }
    if pal <= digits {
        total += 1;
    }
    total
}

pub fn palindrome_count(lo: i64, hi: i64) -> i64 {
    (count_upto(hi as i128) - count_upto(lo as i128 - 1)) as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn isp(x: i64) -> bool {
        let s = x.to_string();
        s.chars().rev().collect::<String>() == s
    }
    #[test]
    fn t() {
        let mut pre = vec![0i64; 20001];
        let mut c = 0;
        for x in 0..=20000i64 { if isp(x) { c += 1; } pre[x as usize] = c; }
        for lo in 0..300i64 { for hi in lo..1300 {
            let exp = pre[hi as usize] - if lo == 0 { 0 } else { pre[lo as usize - 1] };
            assert_eq!(palindrome_count(lo, hi), exp, "{} {}", lo, hi);
        }}
        for hi in 0..=20000i64 { assert_eq!(palindrome_count(0, hi), pre[hi as usize]); }
        assert_eq!(palindrome_count(0, 1_000_000_000_000_000_000), 10 + 9*(1+10+10+100+100+1000+1000+10000+10000+100000+100000+1000000+1000000+10000000+10000000+100000000+100000000));
        assert_eq!(palindrome_count(1_000_000_000_000_000_000, 1_000_000_000_000_000_000), 0);
        assert_eq!(palindrome_count(999_999_999_999_999_999, 1_000_000_000_000_000_000), 1);
        assert_eq!(palindrome_count(0, 0), 1);
        assert_eq!(palindrome_count(10, 10), 0);
        // random range checks near big numbers
        let base = 123456789012i64;
        let mut cnt = 0;
        for x in base..base+2_000_000 { if isp(x) { cnt += 1; } }
        assert_eq!(palindrome_count(base, base + 1_999_999), cnt);
    }
}
