pub fn majority(a: &[i64]) -> i64 {
    let n = a.len();
    if n == 0 {
        return -1;
    }
    // Boyer-Moore candidate, then verify.
    let mut cand = a[0];
    let mut cnt: usize = 0;
    for &x in a {
        if cnt == 0 {
            cand = x;
            cnt = 1;
        } else if x == cand {
            cnt += 1;
        } else {
            cnt -= 1;
        }
    }
    let occ = a.iter().filter(|&&x| x == cand).count();
    if occ * 2 > n {
        cand
    } else {
        -1
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(a: &[i64]) -> i64 {
        for &x in a {
            if a.iter().filter(|&&y| y == x).count() * 2 > a.len() {
                return x;
            }
        }
        -1
    }
    #[test]
    fn t() {
        assert_eq!(majority(&[]), -1);
        assert_eq!(majority(&[5]), 5);
        assert_eq!(majority(&[1, 2]), -1);
        assert_eq!(majority(&[2, 2]), 2);
        assert_eq!(majority(&[1, 2, 1]), 1);
        assert_eq!(majority(&[1, 1, 2, 2]), -1);
        assert_eq!(majority(&[0, 0, 1]), 0);
        let mut s: u64 = 12345;
        for _ in 0..20000 {
            s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let n = (s >> 33) as usize % 12;
            let m = 1 + (s >> 40) as i64 % 3;
            let mut v = vec![];
            for _ in 0..n {
                s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                v.push((s >> 33) as i64 % m);
            }
            assert_eq!(majority(&v), brute(&v), "{:?}", v);
        }
    }
}
