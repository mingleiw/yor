// ways[len][sum] = number of digit strings of length len with digit sum = sum
fn ways_table() -> Vec<Vec<i128>> {
    let max_len = 20usize;
    let max_sum = 9 * max_len;
    let mut w = vec![vec![0i128; max_sum + 1]; max_len + 1];
    w[0][0] = 1;
    for len in 1..=max_len {
        for sum in 0..=max_sum {
            let mut t = 0i128;
            for d in 0..=9usize {
                if d <= sum {
                    t += w[len - 1][sum - d];
                }
            }
            w[len][sum] = t;
        }
    }
    w
}

// count x in [0, n] with digit sum == s; n may be negative (returns 0)
fn count_upto(n: i128, s: i64, w: &Vec<Vec<i128>>) -> i128 {
    if n < 0 || s < 0 {
        return 0;
    }
    let s = s as usize;
    let digits: Vec<usize> = n.to_string().bytes().map(|b| (b - b'0') as usize).collect();
    let len = digits.len();
    let max_sum = w[0].len() - 1;
    let mut total = 0i128;
    let mut prefix = 0usize;
    for (i, &d) in digits.iter().enumerate() {
        let rem = len - i - 1;
        for dd in 0..d {
            let used = prefix + dd;
            if used <= s {
                let need = s - used;
                if need <= max_sum {
                    total += w[rem][need];
                }
            }
        }
        prefix += d;
        if prefix > s {
            return total;
        }
    }
    if prefix == s {
        total += 1;
    }
    total
}

pub fn digit_sum_count(lo: i64, hi: i64, s: i64) -> i64 {
    if lo > hi || s < 0 {
        return 0;
    }
    let w = ways_table();
    let lo = lo as i128;
    let hi = hi as i128;
    let mut total: i128 = 0;
    if lo >= 0 {
        total += count_upto(hi, s, &w) - count_upto(lo - 1, s, &w);
    } else if hi <= 0 {
        // x in [lo, hi], |x| in [-hi, -lo]
        total += count_upto(-lo, s, &w) - count_upto(-hi - 1, s, &w);
    } else {
        // negatives: |x| in [1, -lo]
        total += count_upto(-lo, s, &w) - count_upto(0, s, &w);
        // non-negatives: [0, hi]
        total += count_upto(hi, s, &w);
    }
    total as i64
}
