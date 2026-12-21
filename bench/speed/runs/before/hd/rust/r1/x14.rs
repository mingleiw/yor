pub fn lru(cap: i64, ops: &[i64]) -> Vec<i64> {
    let cap = if cap < 0 { 0usize } else { cap as usize };
    // front = least recently used
    let mut c: Vec<(i64, i64)> = Vec::new();
    let mut out = Vec::new();
    for t in ops.chunks_exact(3) {
        let (op, k, v) = (t[0], t[1], t[2]);
        match op {
            1 => {
                if let Some(p) = c.iter().position(|e| e.0 == k) {
                    let e = c.remove(p);
                    out.push(e.1);
                    c.push(e);
                } else {
                    out.push(-1);
                }
            }
            2 => {
                if cap == 0 {
                    continue;
                }
                if let Some(p) = c.iter().position(|e| e.0 == k) {
                    c.remove(p);
                }
                c.push((k, v));
                if c.len() > cap {
                    c.remove(0);
                }
            }
            _ => {}
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        let ops = [2, 1, 1, 2, 2, 2, 1, 1, 0, 2, 3, 3, 1, 2, 0, 2, 4, 4, 1, 1, 0, 1, 3, 0, 1, 4, 0];
        assert_eq!(lru(2, &ops), vec![1, -1, -1, 3, 4]);
        assert_eq!(lru(0, &[2, 1, 5, 1, 1, 0]), vec![-1]);
        assert_eq!(lru(1, &[2, 1, 5, 3, 1, 0, 1, 1, 0, 2, 1, 7, 1, 1, 0]), vec![5, 7]);
        assert_eq!(lru(2, &[2, 1, 1, 2, 2, 2, 2, 1, 10, 2, 3, 3, 1, 2, 0, 1, 1, 0]), vec![-1, 10]);
        assert_eq!(lru(1, &[2, 1, -1, 1, 1, 0]), vec![-1]);
        assert_eq!(lru(3, &[]), Vec::<i64>::new());
    }
}
