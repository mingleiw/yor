pub fn free_slots(busy: &[i64], lo: i64, hi: i64, minlen: i64) -> Vec<i64> {
    let lo = lo as i128;
    let hi = hi as i128;
    let minlen = minlen as i128;
    let mut iv: Vec<(i128, i128)> = Vec::new();
    let mut i = 0usize;
    while i + 1 < busy.len() {
        let s = (busy[i] as i128).max(lo);
        let e = (busy[i + 1] as i128).min(hi);
        i += 2;
        if s < e {
            iv.push((s, e));
        }
    }
    iv.sort();
    let mut out = Vec::new();
    let mut cur = lo;
    let push = |x: i128, y: i128, out: &mut Vec<i64>| {
        if y > x && y - x >= minlen {
            out.push(x as i64);
            out.push(y as i64);
        }
    };
    for &(s, e) in &iv {
        if s > cur {
            push(cur, s, &mut out);
        }
        if e > cur {
            cur = e;
        }
    }
    if hi > cur {
        push(cur, hi, &mut out);
    }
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
        assert_eq!(free_slots(&[-5, 1, 9, 20, 5, 5, 7, 3], 0, 10, 1), vec![1, 9]);
        assert_eq!(free_slots(&[2, 4, 4, 6], 0, 10, 1), vec![0, 2, 6, 10]);
        let m = 1_000_000_000_000_000_000i64;
        assert_eq!(free_slots(&[], -m, m, m), vec![-m, m]);
        assert_eq!(free_slots(&[-m, m], -m, m, 1), Vec::<i64>::new());
        assert_eq!(free_slots(&[0, 1], -m, m, m), vec![-m, 0]);
    }
}
