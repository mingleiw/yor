pub fn count_close_pairs(a: &[i64], d: i64) -> i64 {
    let n = a.len();
    if n < 2 {
        return 0;
    }
    let dd = d as i128;
    let mut i = 0usize;
    let mut cnt: i64 = 0;
    for j in 0..n {
        while (a[j] as i128) - (a[i] as i128) > dd {
            i += 1;
        }
        cnt += (j - i) as i64;
    }
    cnt
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(a: &[i64], d: i64) -> i64 {
        let mut c = 0;
        for i in 0..a.len() {
            for j in i + 1..a.len() {
                if (a[j] as i128) - (a[i] as i128) <= d as i128 {
                    c += 1;
                }
            }
        }
        c
    }
    #[test]
    fn t() {
        assert_eq!(count_close_pairs(&[], 0), 0);
        assert_eq!(count_close_pairs(&[5], 0), 0);
        assert_eq!(count_close_pairs(&[1, 1, 1], 0), 3);
        assert_eq!(count_close_pairs(&[i64::MIN, i64::MAX], i64::MAX), 0);
        assert_eq!(count_close_pairs(&[i64::MIN, 0, i64::MAX], i64::MAX), 1);
        assert_eq!(count_close_pairs(&[i64::MIN, -1, i64::MAX], i64::MAX), 1);
        assert_eq!(count_close_pairs(&[i64::MIN, i64::MIN, i64::MAX, i64::MAX], 0), 2);
        let mut seed: u64 = 12345;
        for _ in 0..3000 {
            let n = (seed % 12) as usize;
            let mut v = Vec::new();
            for _ in 0..n {
                seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                let x = if seed % 5 == 0 { seed as i64 } else { ((seed >> 33) % 20) as i64 - 10 };
                v.push(x);
            }
            v.sort();
            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
            let d = if seed % 4 == 0 { i64::MAX - (seed >> 40) as i64 } else { ((seed >> 33) % 15) as i64 };
            assert_eq!(count_close_pairs(&v, d), brute(&v, d), "{:?} {}", v, d);
        }
    }
}
