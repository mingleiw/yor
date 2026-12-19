// Task q05: heap_sim

#[derive(Clone, Copy, Debug)]
struct Blk {
    start: i64,
    len: i64,
    alloc: bool,
}

fn round4(n: i64) -> i64 {
    (n + 3) / 4 * 4
}

fn coalesce(blocks: &mut Vec<Blk>) {
    let mut out: Vec<Blk> = Vec::with_capacity(blocks.len());
    for b in blocks.iter() {
        if b.len <= 0 {
            continue;
        }
        if let Some(last) = out.last_mut() {
            if !last.alloc && !b.alloc {
                last.len += b.len;
                continue;
            }
        }
        out.push(*b);
    }
    *blocks = out;
}

fn find_alloc_index(blocks: &[Blk], a: i64) -> Option<usize> {
    blocks.iter().position(|b| b.alloc && b.start == a)
}

/// Best fit by the ALLOC rule: returns index of chosen free block.
fn best_fit(blocks: &[Blk], m: i64) -> Option<usize> {
    let mut best: Option<usize> = None;
    for (i, b) in blocks.iter().enumerate() {
        if !b.alloc && b.len >= m {
            match best {
                None => best = Some(i),
                Some(j) => {
                    if b.len < blocks[j].len {
                        best = Some(i);
                    }
                }
            }
        }
    }
    best
}

/// Place an allocated block [s, s+m) inside free block at index i.
fn place(blocks: &mut Vec<Blk>, i: usize, s: i64, m: i64) {
    let f = blocks[i];
    let end = f.start + f.len;
    let mut repl: Vec<Blk> = Vec::new();
    if s > f.start {
        repl.push(Blk { start: f.start, len: s - f.start, alloc: false });
    }
    repl.push(Blk { start: s, len: m, alloc: true });
    if s + m < end {
        repl.push(Blk { start: s + m, len: end - (s + m), alloc: false });
    }
    blocks.splice(i..i + 1, repl);
    coalesce(blocks);
}

pub fn heap_sim(size: i64, ops: &[i64]) -> Vec<i64> {
    // Parse first.
    let mut cmds: Vec<(i64, i64, i64)> = Vec::new();
    let mut i = 0usize;
    while i < ops.len() {
        let op = ops[i];
        let nargs = match op {
            1 | 2 => 1,
            3 | 4 => 2,
            _ => return vec![-1, cmds.len() as i64],
        };
        // need indices i+1..=i+nargs to exist
        if i + nargs >= ops.len() {
            return vec![-1, cmds.len() as i64];
        }
        let a = ops[i + 1];
        let b = if nargs == 2 { ops[i + 2] } else { 0 };
        cmds.push((op, a, b));
        i += nargs + 1;
    }

    let mut blocks: Vec<Blk> = vec![Blk { start: 0, len: size, alloc: false }];
    let mut res: Vec<i64> = Vec::new();

    for &(op, a, b) in cmds.iter() {
        let r = match op {
            1 => {
                let n = a;
                if n < 1 {
                    -3
                } else {
                    let m = round4(n);
                    match best_fit(&blocks, m) {
                        None => -1,
                        Some(idx) => {
                            let s = blocks[idx].start;
                            place(&mut blocks, idx, s, m);
                            s
                        }
                    }
                }
            }
            4 => {
                let al = a;
                let n = b;
                if !matches!(al, 4 | 8 | 16 | 32 | 64) || n < 1 {
                    -3
                } else {
                    let m = round4(n);
                    let mut best: Option<(usize, i64)> = None;
                    for (k, blk) in blocks.iter().enumerate() {
                        if blk.alloc {
                            continue;
                        }
                        let s = (blk.start + al - 1) / al * al;
                        if s + m <= blk.start + blk.len {
                            match best {
                                None => best = Some((k, s)),
                                Some((j, _)) => {
                                    if blk.len < blocks[j].len {
                                        best = Some((k, s));
                                    }
                                }
                            }
                        }
                    }
                    match best {
                        None => -1,
                        Some((k, s)) => {
                            place(&mut blocks, k, s, m);
                            s
                        }
                    }
                }
            }
            2 => match find_alloc_index(&blocks, a) {
                None => -2,
                Some(idx) => {
                    blocks[idx].alloc = false;
                    coalesce(&mut blocks);
                    0
                }
            },
            3 => match find_alloc_index(&blocks, a) {
                None => -2,
                Some(idx) => {
                    let n = b;
                    if n < 1 {
                        -3
                    } else {
                        let m = round4(n);
                        let c = blocks[idx].len;
                        if m == c {
                            a
                        } else if m < c {
                            blocks[idx].len = m;
                            blocks.insert(
                                idx + 1,
                                Blk { start: a + m, len: c - m, alloc: false },
                            );
                            coalesce(&mut blocks);
                            a
                        } else {
                            let next_free = idx + 1 < blocks.len()
                                && !blocks[idx + 1].alloc
                                && c + blocks[idx + 1].len >= m;
                            if next_free {
                                let grow = m - c;
                                blocks[idx].len = m;
                                blocks[idx + 1].start += grow;
                                blocks[idx + 1].len -= grow;
                                coalesce(&mut blocks);
                                a
                            } else {
                                match best_fit(&blocks, m) {
                                    None => -1,
                                    Some(fi) => {
                                        let s = blocks[fi].start;
                                        place(&mut blocks, fi, s, m);
                                        let oi = find_alloc_index(&blocks, a)
                                            .expect("old block present");
                                        blocks[oi].alloc = false;
                                        coalesce(&mut blocks);
                                        s
                                    }
                                }
                            }
                        }
                    }
                }
            },
            _ => unreachable!(),
        };
        res.push(r);
    }

    let frees: Vec<&Blk> = blocks.iter().filter(|b| !b.alloc).collect();
    res.push(frees.len() as i64);
    for f in frees {
        res.push(f.start);
        res.push(f.len);
    }
    let used: i64 = blocks.iter().filter(|b| b.alloc).map(|b| b.len).sum();
    res.push(used);
    res
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        assert_eq!(heap_sim(32, &[1, 5]), vec![0, 1, 8, 24, 8]);
        assert_eq!(
            heap_sim(32, &[1, 5, 1, 4, 2, 0, 1, 4]),
            vec![0, 8, 0, 0, 2, 4, 4, 12, 20, 8]
        );
        assert_eq!(heap_sim(64, &[1, 4, 4, 16, 4]), vec![0, 16, 2, 4, 12, 20, 44, 8]);
        assert_eq!(heap_sim(32, &[1]), vec![-1, 0]);
        assert_eq!(heap_sim(32, &[1, 4, 7]), vec![-1, 1]);
        assert_eq!(heap_sim(32, &[3, 0]), vec![-1, 0]);
        assert_eq!(heap_sim(32, &[1, 4, 4, 8]), vec![-1, 1]);
        assert_eq!(heap_sim(32, &[]), vec![1, 0, 32, 0]);
        assert_eq!(heap_sim(32, &[1, 4, 3, 0, 12]), vec![0, 0, 1, 12, 20, 12]);
        assert_eq!(
            heap_sim(32, &[1, 4, 1, 4, 3, 0, 8]),
            vec![0, 4, 8, 2, 0, 4, 16, 16, 12]
        );
        assert_eq!(heap_sim(32, &[1, 12, 3, 0, 4]), vec![0, 0, 1, 4, 28, 4]);
        assert_eq!(heap_sim(32, &[2, 3]), vec![-2, 1, 0, 32, 0]);
        assert_eq!(heap_sim(32, &[1, 0]), vec![-3, 1, 0, 32, 0]);
        assert_eq!(heap_sim(32, &[4, 3, 4]), vec![-3, 1, 0, 32, 0]);
        assert_eq!(heap_sim(32, &[3, 5, 0]), vec![-2, 1, 0, 32, 0]);
        assert_eq!(heap_sim(32, &[1, 100]), vec![-1, 1, 0, 32, 0]);
        assert_eq!(heap_sim(32, &[1, 32, 2, 0]), vec![0, 0, 1, 0, 32, 0]);
        // realloc move where no space: nothing changes
        assert_eq!(heap_sim(8, &[1, 4, 1, 4, 3, 0, 8]), vec![0, 4, -1, 0, 8]);
        // realloc fills next exactly
        assert_eq!(heap_sim(8, &[1, 4, 3, 0, 8]), vec![0, 0, 0, 8]);
        // realloc moves into previous free block merging with old
        assert_eq!(
            heap_sim(32, &[1, 8, 1, 4, 1, 4, 2, 0, 3, 8, 8]),
            vec![0, 8, 12, 0, 0, 2, 8, 4, 16, 16, 12]
        );
        // aligned with too-small region after alignment
        assert_eq!(heap_sim(16, &[1, 4, 4, 64, 4]), vec![0, -1, 1, 4, 12, 4]);
        assert_eq!(heap_sim(32, &[5, 1]), vec![-1, 0]);
    }
}
