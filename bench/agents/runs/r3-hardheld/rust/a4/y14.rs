pub fn lfu(cap: i64, ops: &[i64]) -> Vec<i64> {
    // entries: (key, value, count, last_used_tick)
    let mut cache: Vec<(i64, i64, u64, u64)> = Vec::new();
    let mut tick: u64 = 0;
    let mut out = Vec::new();
    for t in ops.chunks_exact(3) {
        let (op, key, val) = (t[0], t[1], t[2]);
        match op {
            1 => {
                if let Some(e) = cache.iter_mut().find(|e| e.0 == key) {
                    tick += 1;
                    e.2 += 1;
                    e.3 = tick;
                    out.push(e.1);
                } else {
                    out.push(-1);
                }
            }
            2 => {
                if let Some(e) = cache.iter_mut().find(|e| e.0 == key) {
                    tick += 1;
                    e.1 = val;
                    e.2 += 1;
                    e.3 = tick;
                } else {
                    if cap <= 0 {
                        continue;
                    }
                    if cache.len() as i64 >= cap {
                        let mut idx = 0;
                        for i in 1..cache.len() {
                            let (a, b) = (&cache[i], &cache[idx]);
                            if a.2 < b.2 || (a.2 == b.2 && a.3 < b.3) {
                                idx = i;
                            }
                        }
                        cache.remove(idx);
                    }
                    tick += 1;
                    cache.push((key, val, 1, tick));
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
    fn leetcode() {
        // put1,1 put2,2 get1 put3,3 get2 get3 put4,4 get1 get3 get4
        let ops = [2,1,1, 2,2,2, 1,1,0, 2,3,3, 1,2,0, 1,3,0, 2,4,4, 1,1,0, 1,3,0, 1,4,0];
        assert_eq!(lfu(2, &ops), vec![1, -1, 3, -1, 3, 4]);
    }
    #[test]
    fn cap0() {
        assert_eq!(lfu(0, &[2,1,1, 1,1,0]), vec![-1]);
    }
    #[test]
    fn update_counts() {
        // cap 1: put 5; put 5 again (update) ; put 6 evicts 5
        assert_eq!(lfu(1, &[2,5,7, 2,5,8, 1,5,0, 2,6,9, 1,5,0, 1,6,0, 9,6,0]), vec![8, -1, 9]);
    }
}
