pub fn free_slots(busy: &[i64], lo: i64, hi: i64, minlen: i64) -> Vec<i64> {
    let mut iv: Vec<(i64, i64)> = Vec::new();
    let mut i = 0usize;
    while i + 1 < busy.len() {
        let (s, e) = (busy[i], busy[i + 1]);
        i += 2;
        if s >= e {
            continue;
        }
        let s2 = s.max(lo);
        let e2 = e.min(hi);
        if s2 < e2 {
            iv.push((s2, e2));
        }
    }
    iv.sort();
    let mut out = Vec::new();
    let push = |x: i64, y: i64, out: &mut Vec<i64>| {
        if x < y && (y as i128 - x as i128) >= minlen as i128 {
            out.push(x);
            out.push(y);
        }
    };
    let mut cur = lo;
    for &(s, e) in &iv {
        if s > cur {
            push(cur, s, &mut out);
        }
        if e > cur {
            cur = e;
        }
    }
    push(cur, hi, &mut out);
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(free_slots(&[], 0, 10, 1), vec![0, 10]);
        assert_eq!(free_slots(&[], 5, 5, 1), Vec::<i64>::new());
        assert_eq!(free_slots(&[2, 4, 3, 6, 8, 9], 0, 10, 1), vec![0, 2, 6, 8, 9, 10]);
        assert_eq!(free_slots(&[2, 4, 3, 6, 8, 9], 0, 10, 2), vec![0, 2, 6, 8]);
        assert_eq!(free_slots(&[5, 5, 7, 3], 0, 10, 1), vec![0, 10]);
        assert_eq!(free_slots(&[-100, 3, 8, 100], 0, 10, 1), vec![3, 8]);
        assert_eq!(free_slots(&[-100, 100], 0, 10, 1), Vec::<i64>::new());
        let m = 1_000_000_000_000_000_000i64;
        assert_eq!(free_slots(&[], -m, m, m), vec![-m, m]);
        assert_eq!(free_slots(&[0, 1], -m, m, m), vec![-m, 0]);
        assert_eq!(free_slots(&[-m, m], -m, m, 1), Vec::<i64>::new());
    }
    #[test]
    fn brute() {
        let mut seed: u64 = 12345;
        let mut rnd = |k: i64| -> i64 { seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); ((seed >> 33) % (k as u64)) as i64 };
        for _ in 0..20000 {
            let n = rnd(6) as usize;
            let busy: Vec<i64> = (0..2 * n).map(|_| rnd(30) - 10).collect();
            let lo = rnd(20) - 5; let hi = lo + rnd(15); let minlen = rnd(5) + 1;
            let free = |p: i64| !(0..n).any(|j| busy[2*j] <= p && p < busy[2*j+1]);
            let mut exp = Vec::new();
            let mut x = lo;
            while x < hi {
                if free(x) { let mut y = x; while y < hi && free(y) { y += 1; } if y - x >= minlen { exp.push(x); exp.push(y); } x = y; } else { x += 1; }
            }
            assert_eq!(free_slots(&busy, lo, hi, minlen), exp, "{:?} {} {} {}", busy, lo, hi, minlen);
        }
    }
}
