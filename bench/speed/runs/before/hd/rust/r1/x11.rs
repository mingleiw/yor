pub fn bowling(rolls: &[i64]) -> i64 {
    let r = rolls;
    if r.iter().any(|&x| !(0..=10).contains(&x)) {
        return -1;
    }
    let n = r.len();
    let mut i = 0usize;
    let mut starts = [0usize; 9];
    for f in 0..9 {
        if i >= n {
            return -1;
        }
        starts[f] = i;
        if r[i] == 10 {
            i += 1;
        } else {
            if i + 1 >= n {
                return -1;
            }
            if r[i] + r[i + 1] > 10 {
                return -1;
            }
            i += 2;
        }
    }
    if i + 1 >= n {
        return -1;
    }
    let a = r[i];
    let b = r[i + 1];
    let len10;
    if a == 10 {
        if i + 2 >= n {
            return -1;
        }
        let c = r[i + 2];
        if b < 10 && b + c > 10 {
            return -1;
        }
        len10 = 3;
    } else if a + b > 10 {
        return -1;
    } else if a + b == 10 {
        if i + 2 >= n {
            return -1;
        }
        len10 = 3;
    } else {
        len10 = 2;
    }
    if i + len10 != n {
        return -1;
    }
    let mut s = 0i64;
    for &j in starts.iter() {
        if r[j] == 10 {
            s += 10 + r[j + 1] + r[j + 2];
        } else if r[j] + r[j + 1] == 10 {
            s += 10 + r[j + 2];
        } else {
            s += r[j] + r[j + 1];
        }
    }
    s += r[i..n].iter().sum::<i64>();
    s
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
        assert_eq!(bowling(&[0; 19]), -1);
        assert_eq!(bowling(&[0; 21]), -1);
        assert_eq!(bowling(&[5; 21]), 150);
        assert_eq!(bowling(&[]), -1);
        let mut g = vec![10; 9];
        g.extend([10, 5, 6]);
        assert_eq!(bowling(&g), -1);
        let mut g = vec![10; 9];
        g.extend([10, 5, 5]);
        assert_eq!(bowling(&g), 30 * 8 + 25 + 20);
        let mut g = vec![10; 9];
        g.extend([0, 10, 10]);
        assert_eq!(bowling(&g), 270);
        let mut g = vec![10; 9];
        g.extend([10, 10, 7]);
        assert_eq!(bowling(&g), 30 * 9 + 27);
        let mut g = vec![0; 18];
        g.extend([3, 4, 5]);
        assert_eq!(bowling(&g), -1);
        let mut g = vec![0; 18];
        g.extend([3, 4]);
        assert_eq!(bowling(&g), 7);
        let mut g = vec![5, 6];
        g.extend([0; 18]);
        assert_eq!(bowling(&g), -1);
        let mut g = vec![0; 20];
        g[3] = 11;
        assert_eq!(bowling(&g), -1);
        let mut g = vec![0; 20];
        g[3] = -1;
        assert_eq!(bowling(&g), -1);
        assert_eq!(bowling(&[10, 3, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]), 24);
        assert_eq!(bowling(&[0, 10, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]), 16);
    }
}
