pub fn bookings(req: &[i64], cap: i64) -> Vec<i64> {
    let mut acc: Vec<(i64, i64)> = Vec::new();
    let mut res = Vec::new();
    for (i, p) in req.chunks_exact(2).enumerate() {
        let (s, e) = (p[0], p[1]);
        if s >= e {
            res.push(i as i64);
            continue;
        }
        // overlap count is piecewise constant; it can only increase at
        // starts of accepted bookings, so check s and those starts in (s, e).
        let mut pts = vec![s];
        for &(a, _) in &acc {
            if a > s && a < e {
                pts.push(a);
            }
        }
        let ok = pts.iter().all(|&x| {
            let c = acc.iter().filter(|&&(a, b)| a <= x && x < b).count() as i64;
            c < cap
        });
        if ok {
            acc.push((s, e));
            res.push(i as i64);
        }
    }
    res
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(bookings(&[], 1), Vec::<i64>::new());
        assert_eq!(bookings(&[1, 5, 5, 10, 4, 6], 1), vec![0, 1]);
        assert_eq!(bookings(&[1, 5, 5, 1, 3, 3], 0), vec![1, 2]);
        assert_eq!(bookings(&[1, 5, 2, 6, 3, 4, 0, 2], 2), vec![0, 1, 3]);
        let big = 1_000_000_000_000_000_000i64;
        assert_eq!(bookings(&[-big, big, -big, big, 0, 1], 2), vec![0, 1]);
    }
    // brute force on small integer ranges
    #[test]
    fn brute() {
        let mut seed: u64 = 12345;
        let mut rnd = |m: u64| { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; seed % m };
        for _ in 0..3000 {
            let n = rnd(12) as usize;
            let cap = rnd(4) as i64;
            let req: Vec<i64> = (0..2 * n).map(|_| rnd(15) as i64 - 3).collect();
            let mut cnt = vec![0i64; 40];
            let mut exp = vec![];
            for i in 0..n {
                let (s, e) = (req[2 * i], req[2 * i + 1]);
                if s >= e { exp.push(i as i64); continue; }
                if (s..e).all(|t| cnt[(t + 10) as usize] < cap) {
                    for t in s..e { cnt[(t + 10) as usize] += 1; }
                    exp.push(i as i64);
                }
            }
            assert_eq!(bookings(&req, cap), exp);
        }
    }
}
