// Task q05: heap_sim

type Block = (i64, i64, bool); // (start, len, allocated)

fn round4(n: i64) -> i64 {
    (n + 3) / 4 * 4
}

fn round_up(x: i64, al: i64) -> i64 {
    (x + al - 1) / al * al
}

fn normalize(b: &mut Vec<Block>) {
    b.retain(|x| x.1 > 0);
    let mut out: Vec<Block> = Vec::with_capacity(b.len());
    for &blk in b.iter() {
        if let Some(last) = out.last_mut() {
            if !last.2 && !blk.2 {
                last.1 += blk.1;
                continue;
            }
        }
        out.push(blk);
    }
    *b = out;
}

/// Best fit: among free blocks that can hold m units at an address that is a
/// multiple of `al`, the one with smallest length, then lowest address.
fn best_fit(b: &[Block], m: i64, al: i64) -> Option<(usize, i64)> {
    let mut best: Option<(i64, i64, usize, i64)> = None; // (len, start, idx, s)
    for (idx, &(st, ln, alloc)) in b.iter().enumerate() {
        if alloc {
            continue;
        }
        let s = round_up(st, al);
        if s + m <= st + ln {
            let key = (ln, st);
            match best {
                Some((bl, bs, _, _)) if (bl, bs) <= key => {}
                _ => best = Some((ln, st, idx, s)),
            }
        }
    }
    best.map(|(_, _, idx, s)| (idx, s))
}

fn place(b: &mut Vec<Block>, idx: usize, s: i64, m: i64) {
    let (st, ln, _) = b[idx];
    let mut pieces: Vec<Block> = Vec::new();
    if s > st {
        pieces.push((st, s - st, false));
    }
    pieces.push((s, m, true));
    if st + ln > s + m {
        pieces.push((s + m, st + ln - s - m, false));
    }
    b.splice(idx..idx + 1, pieces);
}

fn find_alloc(b: &[Block], a: i64) -> Option<usize> {
    b.iter().position(|&(st, _, alloc)| alloc && st == a)
}

pub fn heap_sim(size: i64, ops: &[i64]) -> Vec<i64> {
    // Parse commands first.
    let mut cmds: Vec<(i64, i64, i64)> = Vec::new();
    let mut i = 0usize;
    while i < ops.len() {
        let op = ops[i];
        let need = match op {
            1 | 2 => 1,
            3 | 4 => 2,
            _ => return vec![-1, cmds.len() as i64],
        };
        if i + need >= ops.len() {
            return vec![-1, cmds.len() as i64];
        }
        let x = ops[i + 1];
        let y = if need == 2 { ops[i + 2] } else { 0 };
        cmds.push((op, x, y));
        i += need + 1;
    }

    let mut b: Vec<Block> = vec![(0, size, false)];
    let mut res: Vec<i64> = Vec::new();
    for &(op, x, y) in &cmds {
        let r = match op {
            1 => {
                let n = x;
                if n < 1 {
                    -3
                } else {
                    let m = round4(n);
                    match best_fit(&b, m, 1) {
                        None => -1,
                        Some((idx, s)) => {
                            place(&mut b, idx, s, m);
                            s
                        }
                    }
                }
            }
            4 => {
                let al = x;
                let n = y;
                if !matches!(al, 4 | 8 | 16 | 32 | 64) || n < 1 {
                    -3
                } else {
                    let m = round4(n);
                    match best_fit(&b, m, al) {
                        None => -1,
                        Some((idx, s)) => {
                            place(&mut b, idx, s, m);
                            s
                        }
                    }
                }
            }
            2 => {
                let a = x;
                match find_alloc(&b, a) {
                    None => -2,
                    Some(idx) => {
                        b[idx].2 = false;
                        normalize(&mut b);
                        0
                    }
                }
            }
            _ => {
                // 3: realloc
                let a = x;
                let n = y;
                match find_alloc(&b, a) {
                    None => -2,
                    Some(idx) => {
                        if n < 1 {
                            -3
                        } else {
                            let m = round4(n);
                            let c = b[idx].1;
                            if m == c {
                                a
                            } else if m < c {
                                b[idx].1 = m;
                                b.insert(idx + 1, (a + m, c - m, false));
                                normalize(&mut b);
                                a
                            } else if idx + 1 < b.len() && !b[idx + 1].2 && c + b[idx + 1].1 >= m {
                                let d = m - c;
                                b[idx].1 = m;
                                b[idx + 1].0 += d;
                                b[idx + 1].1 -= d;
                                normalize(&mut b);
                                a
                            } else {
                                match best_fit(&b, m, 1) {
                                    None => -1,
                                    Some((j, s)) => {
                                        place(&mut b, j, s, m);
                                        let old = find_alloc(&b, a).unwrap();
                                        b[old].2 = false;
                                        normalize(&mut b);
                                        s
                                    }
                                }
                            }
                        }
                    }
                }
            }
        };
        res.push(r);
    }
    let free: Vec<&Block> = b.iter().filter(|x| !x.2).collect();
    res.push(free.len() as i64);
    for f in &free {
        res.push(f.0);
        res.push(f.1);
    }
    let used: i64 = b.iter().filter(|x| x.2).map(|x| x.1).sum();
    res.push(used);
    res
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        assert_eq!(heap_sim(16, &[1, 4, 1, 5, 2, 0, 1, 1]), vec![0, 4, 0, 0, 1, 12, 4, 12]);
        assert_eq!(heap_sim(64, &[1, 4, 4, 16, 4]), vec![0, 16, 2, 4, 12, 20, 44, 8]);
        assert_eq!(heap_sim(16, &[1]), vec![-1, 0]);
        assert_eq!(heap_sim(16, &[1, 4, 7]), vec![-1, 1]);
        assert_eq!(heap_sim(16, &[1, 4, 3, 0]), vec![-1, 1]);
        assert_eq!(heap_sim(16, &[]), vec![1, 0, 16, 0]);
        assert_eq!(heap_sim(32, &[1, 8, 1, 4, 2, 8, 3, 0, 12]), vec![0, 8, 0, 0, 1, 12, 20, 12]);
        assert_eq!(heap_sim(32, &[1, 8, 1, 4, 3, 0, 16]), vec![0, 8, 12, 2, 0, 8, 28, 4, 20]);
        assert_eq!(
            heap_sim(8, &[2, 0, 1, 0, 4, 5, 4, 3, 4, 1, 1, 12]),
            vec![-2, -3, -3, -2, -1, 1, 0, 8, 0]
        );
        assert_eq!(heap_sim(16, &[1, 16, 3, 0, 5]), vec![0, 0, 1, 8, 8, 8]);
        // realloc failing leaves everything unchanged
        assert_eq!(heap_sim(16, &[1, 8, 1, 4, 3, 0, 12]), vec![0, 8, -1, 1, 12, 4, 12]);
        // free merges both sides
        assert_eq!(
            heap_sim(16, &[1, 4, 1, 4, 1, 4, 2, 0, 2, 8, 2, 4]),
            vec![0, 4, 8, 0, 0, 0, 1, 0, 16, 0]
        );
    }
}
