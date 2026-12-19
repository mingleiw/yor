// count of x in [0, n] with digit sum s (n >= 0); returns 0 if n < 0
fn count_upto(n: i64, s: i64) -> i128 {
    if n < 0 || s < 0 {
        return 0;
    }
    let digits: Vec<usize> = n.to_string().bytes().map(|b| (b - b'0') as usize).collect();
    let len = digits.len();
    let s = s as usize;
    if s > 9 * len {
        return 0;
    }
    // ways[m][t] = number of m-digit strings (leading zeros allowed) with digit sum t
    let maxs = 9 * len;
    let mut ways = vec![vec![0i128; maxs + 1]; len + 1];
    ways[0][0] = 1;
    for m in 1..=len {
        for t in 0..=maxs {
            let mut acc = 0i128;
            for d in 0..=9usize {
                if d <= t {
                    acc += ways[m - 1][t - d];
                }
            }
            ways[m][t] = acc;
        }
    }
    let mut total = 0i128;
    let mut prefix = 0usize;
    for (i, &dig) in digits.iter().enumerate() {
        let rem = len - i - 1;
        for d in 0..dig {
            if prefix + d <= s {
                total += ways[rem][s - prefix - d];
            }
        }
        prefix += dig;
        if prefix > s {
            return total;
        }
    }
    if prefix == s {
        total += 1;
    }
    total
}

fn count_range(a: i64, b: i64, s: i64) -> i128 {
    // a, b >= 0 range [a, b]
    if a > b {
        return 0;
    }
    count_upto(b, s) - count_upto(a - 1, s)
}

pub fn digit_sum_count(lo: i64, hi: i64, s: i64) -> i64 {
    let mut total: i128 = 0;
    // non-negative part
    let a = lo.max(0);
    if a <= hi {
        total += count_range(a, hi, s);
    }
    // negative part: x in [lo, min(hi, -1)] -> |x| in [max(-hi,1), -lo]
    let nb = hi.min(-1);
    if lo <= nb {
        total += count_range(-nb, -lo, s);
    }
    total as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    fn ds(x: i64) -> i64 { x.unsigned_abs().to_string().bytes().map(|b| (b - b'0') as i64).sum() }
    fn brute(lo: i64, hi: i64, s: i64) -> i64 { (lo..=hi).filter(|&x| ds(x) == s).count() as i64 }
    #[test]
    fn t() {
        for lo in -130..130i64 {
            for hi in lo..(lo + 60) {
                for s in 0..25 {
                    assert_eq!(digit_sum_count(lo, hi, s), brute(lo, hi, s), "{} {} {}", lo, hi, s);
                }
            }
        }
        for &(lo, hi) in &[(-12345i64, 98765i64), (999_000, 1_001_000), (-1_001_000, -999_000)] {
            for s in 0..60 { assert_eq!(digit_sum_count(lo, hi, s), brute(lo, hi, s)); }
        }
        let e = 1_000_000_000_000_000_000i64;
        assert_eq!(digit_sum_count(-e, e, 0), 1);
        assert_eq!(digit_sum_count(-e, e, 1), 2 * 19);
        assert_eq!(digit_sum_count(-e, e, 200), 0);
        assert_eq!(digit_sum_count(e, e, 1), 1);
        assert_eq!(digit_sum_count(-e, -e, 1), 1);
        assert_eq!(digit_sum_count(0, 0, 0), 1);
        assert_eq!(digit_sum_count(0, e - 1, 162), 1);
        let mut tot = 0; for s in 0..=200 { tot += digit_sum_count(-e, e, s); }
        assert_eq!(tot, 2 * e + 1);
    }
}
