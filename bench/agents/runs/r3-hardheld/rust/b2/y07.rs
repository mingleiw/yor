pub fn perm_rank(p: &[i64]) -> i64 {
    let n = p.len();
    let mut seen = vec![false; n + 1];
    for &x in p {
        if x < 1 || x > n as i64 {
            return -1;
        }
        let xi = x as usize;
        if seen[xi] {
            return -1;
        }
        seen[xi] = true;
    }
    let mut fact = vec![1i128; n + 1];
    for i in 1..=n {
        fact[i] = fact[i - 1] * i as i128;
    }
    let mut rank: i128 = 0;
    for i in 0..n {
        let smaller_after = p[i + 1..].iter().filter(|&&y| y < p[i]).count() as i128;
        rank += smaller_after * fact[n - 1 - i];
    }
    rank as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(perm_rank(&[]), 0);
        assert_eq!(perm_rank(&[1]), 0);
        assert_eq!(perm_rank(&[2, 3, 1]), 3);
        assert_eq!(perm_rank(&[3, 2, 1]), 5);
        assert_eq!(perm_rank(&[1, 1]), -1);
        assert_eq!(perm_rank(&[0, 1]), -1);
        assert_eq!(perm_rank(&[2]), -1);
        assert_eq!(perm_rank(&[-1]), -1);
        let v: Vec<i64> = (1..=20).rev().collect();
        assert_eq!(perm_rank(&v), 2432902008176640000 - 1);
        let v: Vec<i64> = (1..=20).collect();
        assert_eq!(perm_rank(&v), 0);
        let mut v: Vec<i64> = (1..=20).collect(); v[19] = 21;
        assert_eq!(perm_rank(&v), -1);
    }
}
