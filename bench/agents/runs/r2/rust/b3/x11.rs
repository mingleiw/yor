pub fn bowling(rolls: &[i64]) -> i64 {
    if rolls.iter().any(|&r| !(0..=10).contains(&r)) {
        return -1;
    }
    let n = rolls.len();
    let mut i = 0usize;
    let mut score = 0i64;
    for _frame in 0..9 {
        if i >= n {
            return -1;
        }
        if rolls[i] == 10 {
            if i + 2 >= n {
                return -1;
            }
            score += 10 + rolls[i + 1] + rolls[i + 2];
            i += 1;
        } else {
            if i + 1 >= n {
                return -1;
            }
            let s = rolls[i] + rolls[i + 1];
            if s > 10 {
                return -1;
            }
            if s == 10 {
                if i + 2 >= n {
                    return -1;
                }
                score += 10 + rolls[i + 2];
            } else {
                score += s;
            }
            i += 2;
        }
    }
    // frame 10
    let rest = &rolls[i..];
    if rest.len() < 2 {
        return -1;
    }
    let (r1, r2) = (rest[0], rest[1]);
    if r1 == 10 {
        if rest.len() != 3 {
            return -1;
        }
        let r3 = rest[2];
        if r2 != 10 && r2 + r3 > 10 {
            return -1;
        }
        score += r1 + r2 + r3;
    } else if r1 + r2 == 10 {
        if rest.len() != 3 {
            return -1;
        }
        score += 10 + rest[2];
    } else if r1 + r2 < 10 {
        if rest.len() != 2 {
            return -1;
        }
        score += r1 + r2;
    } else {
        return -1;
    }
    score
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
        assert_eq!(bowling(&[]), -1);
        let mut s = vec![5; 21];
        assert_eq!(bowling(&s), 150);
        s[20] = 11;
        assert_eq!(bowling(&s), -1);
        let mut g = vec![0; 18];
        g.extend([10, 5, 6]);
        assert_eq!(bowling(&g), -1);
        let mut g = vec![0; 18];
        g.extend([10, 5, 5]);
        assert_eq!(bowling(&g), 20);
        let mut g = vec![0; 18];
        g.extend([10, 10, 7]);
        assert_eq!(bowling(&g), 27);
        let mut g = vec![0; 18];
        g.extend([6, 5]);
        assert_eq!(bowling(&g), -1);
        let mut g = vec![0; 18];
        g.extend([-1, 5]);
        assert_eq!(bowling(&g), -1);
        // spare in frame 1 then gutter
        let mut g = vec![3, 7, 4];
        g.extend(vec![0; 17]);
        assert_eq!(bowling(&g), 18);
        // 9 strikes then 0,0
        let mut g = vec![10; 9];
        g.extend([0, 0]);
        assert_eq!(bowling(&g), 30 * 7 + 20 + 10);
    }
}
