pub fn lfu(cap: i64, ops: &[i64]) -> Vec<i64> {
    // entries: (key, value, count, last_used)
    let mut cache: Vec<(i64, i64, u64, u64)> = Vec::new();
    let mut clock: u64 = 0;
    let mut out = Vec::new();
    let mut i = 0usize;
    while i + 2 < ops.len() {
        let (op, key, val) = (ops[i], ops[i + 1], ops[i + 2]);
        i += 3;
        clock += 1;
        match op {
            1 => {
                if let Some(e) = cache.iter_mut().find(|e| e.0 == key) {
                    e.2 += 1;
                    e.3 = clock;
                    out.push(e.1);
                } else {
                    out.push(-1);
                }
            }
            2 => {
                if let Some(e) = cache.iter_mut().find(|e| e.0 == key) {
                    e.1 = val;
                    e.2 += 1;
                    e.3 = clock;
                } else {
                    if cap <= 0 {
                        continue;
                    }
                    if cache.len() as i64 >= cap {
                        let mut vi = 0usize;
                        for (idx, e) in cache.iter().enumerate() {
                            let b = &cache[vi];
                            if (e.2, e.3) < (b.2, b.3) {
                                vi = idx;
                            }
                        }
                        cache.remove(vi);
                    }
                    cache.push((key, val, 1, clock));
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
        // LeetCode example cap 2
        let ops = [2,1,1, 2,2,2, 1,1,0, 2,3,3, 1,2,0, 1,3,0, 2,4,4, 1,1,0, 1,3,0, 1,4,0];
        assert_eq!(lfu(2, &ops), vec![1, -1, 3, -1, 3, 4]);
        assert_eq!(lfu(0, &[2,1,1, 1,1,0]), vec![-1]);
        assert_eq!(lfu(1, &[2,1,5, 2,1,7, 1,1,0, 2,2,3, 1,1,0, 1,2,0, 9,0,0]), vec![7, -1, 3]);
        assert_eq!(lfu(1, &[]), Vec::<i64>::new());
    }
}
