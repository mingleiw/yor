pub fn max_overlap(iv: &[i64]) -> i64 {
    // Events: (position, delta). Ends (-1) sort before starts (+1) at the same position,
    // since intervals are half-open.
    let mut ev: Vec<(i64, i32)> = Vec::new();
    for pair in iv.chunks_exact(2) {
        let (s, e) = (pair[0], pair[1]);
        if s < e {
            ev.push((s, 1));
            ev.push((e, -1));
        }
    }
    ev.sort_unstable();
    let mut cur: i64 = 0;
    let mut best: i64 = 0;
    for &(_, d) in &ev {
        cur += d as i64;
        if cur > best {
            best = cur;
        }
    }
    best
}
