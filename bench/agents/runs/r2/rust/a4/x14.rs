pub fn lru(cap: i64, ops: &[i64]) -> Vec<i64> {
    // entries ordered from least recently used (front) to most recently used (back)
    let mut cache: Vec<(i64, i64)> = Vec::new();
    let mut out = Vec::new();
    let mut i = 0usize;
    while i + 2 < ops.len() {
        let (op, key, val) = (ops[i], ops[i + 1], ops[i + 2]);
        i += 3;
        match op {
            1 => {
                if let Some(p) = cache.iter().position(|&(k, _)| k == key) {
                    let e = cache.remove(p);
                    out.push(e.1);
                    cache.push(e);
                } else {
                    out.push(-1);
                }
            }
            2 => {
                if cap <= 0 {
                    continue;
                }
                if let Some(p) = cache.iter().position(|&(k, _)| k == key) {
                    cache.remove(p);
                }
                cache.push((key, val));
                while cache.len() as i64 > cap {
                    cache.remove(0);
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
        assert_eq!(lru(2, &[2,1,1, 2,2,2, 1,1,0, 2,3,3, 1,2,0, 2,4,4, 1,1,0, 1,3,0, 1,4,0]), vec![1,-1,-1,3,4]);
        assert_eq!(lru(0, &[2,1,1, 1,1,0]), vec![-1]);
        assert_eq!(lru(1, &[2,1,5, 2,1,6, 1,1,0, 3,1,1, 2,2,-5, 1,2,0, 1,1,0]), vec![6,-5,-1]);
        assert_eq!(lru(2, &[2,1,1, 2,2,2, 2,1,9, 2,3,3, 1,2,0, 1,1,0]), vec![-1,9]);
    }
}
