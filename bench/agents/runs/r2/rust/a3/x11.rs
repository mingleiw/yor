pub fn bowling(rolls: &[i64]) -> i64 {
    if rolls.iter().any(|&r| r < 0 || r > 10) {
        return -1;
    }
    let n = rolls.len();
    let get = |i: usize| -> Option<i64> { rolls.get(i).copied() };
    let mut i = 0usize;
    let mut score: i64 = 0;
    for _frame in 0..9 {
        let r1 = match get(i) {
            Some(v) => v,
            None => return -1,
        };
        if r1 == 10 {
            let (b1, b2) = match (get(i + 1), get(i + 2)) {
                (Some(a), Some(b)) => (a, b),
                _ => return -1,
            };
            score += 10 + b1 + b2;
            i += 1;
        } else {
            let r2 = match get(i + 1) {
                Some(v) => v,
                None => return -1,
            };
            if r1 + r2 > 10 {
                return -1;
            }
            if r1 + r2 == 10 {
                let b = match get(i + 2) {
                    Some(v) => v,
                    None => return -1,
                };
                score += 10 + b;
            } else {
                score += r1 + r2;
            }
            i += 2;
        }
    }
    // frame 10
    let (r1, r2) = match (get(i), get(i + 1)) {
        (Some(a), Some(b)) => (a, b),
        _ => return -1,
    };
    if r1 == 10 {
        let r3 = match get(i + 2) {
            Some(v) => v,
            None => return -1,
        };
        if r2 != 10 && r2 + r3 > 10 {
            return -1;
        }
        score += r1 + r2 + r3;
        i += 3;
    } else {
        if r1 + r2 > 10 {
            return -1;
        }
        if r1 + r2 == 10 {
            let r3 = match get(i + 2) {
                Some(v) => v,
                None => return -1,
            };
            score += r1 + r2 + r3;
            i += 3;
        } else {
            score += r1 + r2;
            i += 2;
        }
    }
    if i != n {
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
        assert_eq!(bowling(&[5; 21]), 150);
        assert_eq!(bowling(&[9, 0, 9, 0, 9, 0, 9, 0, 9, 0, 9, 0, 9, 0, 9, 0, 9, 0, 9, 0]), 90);
        // frame 10 strike, 5, 6 -> invalid
        let mut v = vec![0; 18];
        v.extend_from_slice(&[10, 5, 6]);
        assert_eq!(bowling(&v), -1);
        let mut v = vec![0; 18];
        v.extend_from_slice(&[10, 5, 5]);
        assert_eq!(bowling(&v), 20);
        let mut v = vec![0; 18];
        v.extend_from_slice(&[10, 10, 7]);
        assert_eq!(bowling(&v), 27);
        let mut v = vec![0; 18];
        v.extend_from_slice(&[10, 0, 10]);
        assert_eq!(bowling(&v), 20);
        let mut v = vec![0; 18];
        v.extend_from_slice(&[3, 7, 10]);
        assert_eq!(bowling(&v), 20);
        let mut v = vec![0; 18];
        v.extend_from_slice(&[3, 6, 1]);
        assert_eq!(bowling(&v), -1);
        let mut v = vec![0; 18];
        v.extend_from_slice(&[3, 8]);
        assert_eq!(bowling(&v), -1);
        // frame with 6+5 invalid
        let mut v = vec![6, 5];
        v.extend_from_slice(&[0; 18]);
        assert_eq!(bowling(&v), -1);
        // out of range
        let mut v = vec![11];
        v.extend_from_slice(&[0; 19]);
        assert_eq!(bowling(&v), -1);
        let mut v = vec![-1, 1];
        v.extend_from_slice(&[0; 18]);
        assert_eq!(bowling(&v), -1);
        // 9 strikes then frame 10 open: 10*9 + bonuses
        let mut v = vec![10; 9];
        v.extend_from_slice(&[3, 4]);
        // frames1-7: 30 each=210; frame8: 10+10+3=23; frame9: 10+3+4=17; frame10: 7
        assert_eq!(bowling(&v), 257);
        // strike then 0,10 spare in frame 2
        let mut v = vec![10, 0, 10, 5, 0];
        v.extend_from_slice(&[0; 14]);
        assert_eq!(bowling(&v), 10 + 10 + 10 + 5 + 5);
    }
}
