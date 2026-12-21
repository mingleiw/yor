pub fn bowling(rolls: &[i64]) -> i64 {
    let r = rolls;
    let n = r.len();
    let ok = |x: i64| (0..=10).contains(&x);
    let mut i = 0usize;
    let mut starts = [0usize; 10];
    for st in starts.iter_mut().take(9) {
        *st = i;
        if i >= n {
            return -1;
        }
        let a = r[i];
        if !ok(a) {
            return -1;
        }
        if a == 10 {
            i += 1;
        } else {
            if i + 1 >= n {
                return -1;
            }
            let b = r[i + 1];
            if !ok(b) || a + b > 10 {
                return -1;
            }
            i += 2;
        }
    }
    starts[9] = i;
    if i + 1 >= n {
        return -1;
    }
    let a = r[i];
    let b = r[i + 1];
    if !ok(a) || !ok(b) {
        return -1;
    }
    let mut len = 2;
    if a == 10 {
        if i + 2 >= n {
            return -1;
        }
        let c = r[i + 2];
        if !ok(c) {
            return -1;
        }
        if b < 10 && b + c > 10 {
            return -1;
        }
        len = 3;
    } else if a + b == 10 {
        if i + 2 >= n {
            return -1;
        }
        if !ok(r[i + 2]) {
            return -1;
        }
        len = 3;
    } else if a + b > 10 {
        return -1;
    }
    if i + len != n {
        return -1;
    }
    let mut total = 0i64;
    for &s in starts.iter().take(9) {
        if r[s] == 10 {
            total += 10 + r[s + 1] + r[s + 2];
        } else if r[s] + r[s + 1] == 10 {
            total += 10 + r[s + 2];
        } else {
            total += r[s] + r[s + 1];
        }
    }
    total += r[starts[9]..n].iter().sum::<i64>();
    total
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(bowling(&[10; 12]), 300);
        assert_eq!(bowling(&[10; 11]), -1);
        assert_eq!(bowling(&[10; 13]), -1);
        assert_eq!(bowling(&[0; 20]), 0);
        assert_eq!(bowling(&[0; 21]), -1);
        assert_eq!(bowling(&[0; 19]), -1);
        assert_eq!(bowling(&[5; 21]), 150);
        assert_eq!(bowling(&[]), -1);
        let mut v = vec![9, 0].repeat(10);
        assert_eq!(bowling(&v), 90);
        v[19] = 2;
        assert_eq!(bowling(&v), -1);
        let mut base = vec![0; 18];
        base.extend([10, 5, 6]);
        assert_eq!(bowling(&base), -1);
        let mut base = vec![0; 18];
        base.extend([10, 10, 5]);
        assert_eq!(bowling(&base), 25);
        let mut base = vec![0; 18];
        base.extend([10, 5, 5]);
        assert_eq!(bowling(&base), 20);
        let mut base = vec![0; 18];
        base.extend([3, 7]);
        assert_eq!(bowling(&base), -1);
        let mut base = vec![0; 18];
        base.extend([3, 7, 10]);
        assert_eq!(bowling(&base), 20);
        let mut base = vec![0; 18];
        base.extend([0, 10, 10]);
        assert_eq!(bowling(&base), 20);
        let mut base = vec![0; 18];
        base.extend([3, 4, 1]);
        assert_eq!(bowling(&base), -1);
        let mut x = vec![0; 20];
        x[0] = 11;
        assert_eq!(bowling(&x), -1);
        x[0] = -1;
        assert_eq!(bowling(&x), -1);
        // spare then strike bonus
        let mut g = vec![5, 5, 10];
        g.extend(vec![0; 16]);
        assert_eq!(bowling(&g), 20 + 10);
        // 0,10 in frame 1 is a spare not strike
        let mut g = vec![0, 10, 3, 0];
        g.extend(vec![0; 16]);
        assert_eq!(bowling(&g), 13 + 3);
        assert_eq!(bowling(&[10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 9]), 299);
        assert_eq!(bowling(&[10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 9, 1]), 289);
        assert_eq!(bowling(&[10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 9, 2]), -1);
    }
}
