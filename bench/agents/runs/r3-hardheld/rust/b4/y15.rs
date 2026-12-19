pub fn bookings(req: &[i64], cap: i64) -> Vec<i64> {
    let mut accepted: Vec<(i64, i64)> = Vec::new();
    let mut out = Vec::new();
    let n = req.len() / 2;
    for i in 0..n {
        let (s, e) = (req[2 * i], req[2 * i + 1]);
        if s >= e {
            out.push(i as i64);
            continue;
        }
        // Max coverage over [s,e) is attained at s or at some accepted start inside.
        let mut ok = true;
        let mut cands = vec![s];
        for &(a, _) in &accepted {
            if a > s && a < e {
                cands.push(a);
            }
        }
        for &p in &cands {
            let cnt = accepted.iter().filter(|&&(a, b)| a <= p && p < b).count() as i64;
            if cnt >= cap {
                ok = false;
                break;
            }
        }
        if ok {
            accepted.push((s, e));
            out.push(i as i64);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(bookings(&[], 1), Vec::<i64>::new());
        assert_eq!(bookings(&[1, 2, 5, 5], 0), vec![1]);
        assert_eq!(bookings(&[0, 10, 5, 15, 10, 20], 1), vec![0, 2]);
        assert_eq!(bookings(&[0, 10, 5, 15, 3, 7, 12, 20], 2), vec![0, 1, 3]);
        let big = 1_000_000_000_000_000_000i64;
        assert_eq!(bookings(&[-big, big, -big, big, 0, 1], 2), vec![0, 1]);
        assert_eq!(bookings(&[0, 5, 5, 10, 4, 6], 1), vec![0, 1]);
    }
}
