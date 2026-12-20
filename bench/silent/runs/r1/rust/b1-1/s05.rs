pub fn insert_interval(iv: &[i64], ns: i64, ne: i64) -> Vec<i64> {
    assert!(iv.len() % 2 == 0, "len(iv) must be even");
    assert!(iv.len() <= 2000, "len(iv) must be <= 2000");
    assert!(ns <= ne, "ns must be <= ne");
    let m = iv.len() / 2;
    for j in 0..m {
        assert!(iv[2 * j] <= iv[2 * j + 1], "interval start must be <= end");
        if j + 1 < m {
            assert!(
                (iv[2 * j + 1] as i128) + 1 < iv[2 * j + 2] as i128,
                "intervals must be sorted, disjoint and not touching"
            );
        }
    }
    let mut out = Vec::with_capacity(iv.len() + 2);
    let mut cs = ns as i128;
    let mut ce = ne as i128;
    let mut placed = false;
    for j in 0..m {
        let s = iv[2 * j] as i128;
        let e = iv[2 * j + 1] as i128;
        if e + 1 < cs {
            out.push(s as i64);
            out.push(e as i64);
        } else if s > ce + 1 {
            if !placed {
                out.push(cs as i64);
                out.push(ce as i64);
                placed = true;
            }
            out.push(s as i64);
            out.push(e as i64);
        } else {
            if s < cs { cs = s; }
            if e > ce { ce = e; }
        }
    }
    if !placed {
        out.push(cs as i64);
        out.push(ce as i64);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    const MN: i64 = i64::MIN;
    const MX: i64 = i64::MAX;
    #[test]
    fn basic() {
        assert_eq!(insert_interval(&[], 1, 2), vec![1, 2]);
        assert_eq!(insert_interval(&[1, 3], 4, 6), vec![1, 6]);
        assert_eq!(insert_interval(&[1, 3], 5, 6), vec![1, 3, 5, 6]);
        assert_eq!(insert_interval(&[5, 6], 1, 3), vec![1, 3, 5, 6]);
        assert_eq!(insert_interval(&[1, 2, 5, 6, 9, 10], 3, 8), vec![1, 10]);
        assert_eq!(insert_interval(&[1, 2, 5, 6, 12, 13], 4, 10), vec![1, 2, 4, 10, 12, 13]);
        assert_eq!(insert_interval(&[1, 10], 3, 4), vec![1, 10]);
        assert_eq!(insert_interval(&[MN, MN, MX, MX], 0, 0), vec![MN, MN, 0, 0, MX, MX]);
        assert_eq!(insert_interval(&[MN, MN], MN + 1, MX), vec![MN, MX]);
        assert_eq!(insert_interval(&[MX, MX], MN, MX - 1), vec![MN, MX]);
        assert_eq!(insert_interval(&[MN, -5, 5, MX], -4, 4), vec![MN, MX]);
        assert_eq!(insert_interval(&[MN, -5, 5, MX], -3, 3), vec![MN, -5, -3, 3, 5, MX]);
    }
    #[test] #[should_panic] fn odd() { insert_interval(&[1], 1, 2); }
    #[test] #[should_panic] fn touch() { insert_interval(&[1, 3, 4, 6], 10, 12); }
    #[test] #[should_panic] fn rev() { insert_interval(&[3, 1], 10, 12); }
    #[test] #[should_panic] fn nsne() { insert_interval(&[], 2, 1); }
    #[test] #[should_panic] fn big() { let v: Vec<i64> = (0..2002).map(|i| i * 3).collect(); insert_interval(&v, MX, MX); }
    #[test] #[should_panic] fn unsorted() { insert_interval(&[MX, MX, MN, MN], 0, 0); }
}
