pub fn max_subarray(a: &[i64]) -> i64 {
    if a.is_empty() {
        return 0;
    }
    let mut best = a[0];
    let mut cur = a[0];
    for &x in &a[1..] {
        cur = if cur > 0 { cur + x } else { x };
        if cur > best {
            best = cur;
        }
    }
    best
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(max_subarray(&[]), 0);
        assert_eq!(max_subarray(&[-5]), -5);
        assert_eq!(max_subarray(&[-5, -2, -9]), -2);
        assert_eq!(max_subarray(&[-2, 1, -3, 4, -1, 2, 1, -5, 4]), 6);
        assert_eq!(max_subarray(&[1000000000; 200]), 200_000_000_000);
        assert_eq!(max_subarray(&[0, -1, 0]), 0);
    }
    #[test]
    fn brute() {
        let mut seed: u64 = 12345;
        for _ in 0..2000 {
            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let n = (seed >> 33) as usize % 12;
            let mut v = Vec::new();
            for _ in 0..n {
                seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                v.push(((seed >> 33) % 21) as i64 - 10);
            }
            let mut b = if n == 0 { 0 } else { i64::MIN };
            for i in 0..n { let mut s = 0; for j in i..n { s += v[j]; b = b.max(s); } }
            assert_eq!(max_subarray(&v), b, "{:?}", v);
        }
    }
}
