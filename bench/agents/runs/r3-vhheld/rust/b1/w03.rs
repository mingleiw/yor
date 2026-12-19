// Task w03: omaha_hilo

// Higher value = better high hand.
fn w03_high_value(cards: &[i64; 5]) -> u64 {
    let mut ranks: Vec<i64> = cards.iter().map(|c| c / 4).collect();
    ranks.sort_unstable_by(|a, b| b.cmp(a));
    let flush = cards.iter().all(|c| c % 4 == cards[0] % 4);
    let mut cnt = [0usize; 13];
    for &r in &ranks {
        cnt[r as usize] += 1;
    }
    let distinct = cnt.iter().filter(|&&x| x > 0).count();
    let mut straight_high: Option<i64> = None;
    if distinct == 5 {
        if ranks[0] - ranks[4] == 4 {
            straight_high = Some(ranks[0]);
        } else if ranks == vec![12, 3, 2, 1, 0] {
            straight_high = Some(3);
        }
    }
    // groups sorted by (count desc, rank desc)
    let mut groups: Vec<(usize, i64)> = (0..13)
        .filter(|&r| cnt[r] > 0)
        .map(|r| (cnt[r], r as i64))
        .collect();
    groups.sort_unstable_by(|a, b| b.cmp(a));
    let counts: Vec<usize> = groups.iter().map(|g| g.0).collect();
    let (cat, keys): (u64, Vec<i64>) = if let (Some(h), true) = (straight_high, flush) {
        (8, vec![h])
    } else if counts[0] == 4 {
        (7, groups.iter().map(|g| g.1).collect())
    } else if counts[0] == 3 && counts[1] == 2 {
        (6, groups.iter().map(|g| g.1).collect())
    } else if flush {
        (5, ranks.clone())
    } else if let Some(h) = straight_high {
        (4, vec![h])
    } else if counts[0] == 3 {
        (3, groups.iter().map(|g| g.1).collect())
    } else if counts[0] == 2 && counts[1] == 2 {
        (2, groups.iter().map(|g| g.1).collect())
    } else if counts[0] == 2 {
        (1, groups.iter().map(|g| g.1).collect())
    } else {
        (0, ranks.clone())
    };
    let mut v = cat;
    for i in 0..5 {
        let k = if i < keys.len() { keys[i] as u64 + 1 } else { 0 };
        v = v * 16 + k;
    }
    v
}

// Lower value = better low hand; None if not qualifying.
fn w03_low_value(cards: &[i64; 5]) -> Option<u64> {
    let mut vals: Vec<i64> = cards
        .iter()
        .map(|c| {
            let r = c / 4;
            if r == 12 {
                1
            } else {
                r + 2
            }
        })
        .collect();
    if vals.iter().any(|&x| x > 8) {
        return None;
    }
    vals.sort_unstable_by(|a, b| b.cmp(a));
    for i in 1..5 {
        if vals[i] == vals[i - 1] {
            return None;
        }
    }
    let mut v = 0u64;
    for &x in &vals {
        v = v * 16 + x as u64;
    }
    Some(v)
}

pub fn omaha_hilo(hole: &[i64], board: &[i64]) -> Vec<i64> {
    let hl = hole.len();
    if !(hl == 8 || hl == 12 || hl == 16 || hl == 20 || hl == 24) || board.len() != 5 {
        return vec![-2];
    }
    let mut seen = [false; 52];
    for &c in hole.iter().chain(board.iter()) {
        if !(0..52).contains(&c) {
            return vec![-2];
        }
        if seen[c as usize] {
            return vec![-2];
        }
        seen[c as usize] = true;
    }
    let np = hl / 4;
    let mut highs = Vec::with_capacity(np);
    let mut lows: Vec<Option<u64>> = Vec::with_capacity(np);
    for p in 0..np {
        let h = &hole[4 * p..4 * p + 4];
        let mut best_hi = 0u64;
        let mut best_lo: Option<u64> = None;
        for a in 0..4 {
            for b in a + 1..4 {
                for x in 0..5 {
                    for y in x + 1..5 {
                        for z in y + 1..5 {
                            let hand = [h[a], h[b], board[x], board[y], board[z]];
                            let hv = w03_high_value(&hand);
                            if hv > best_hi {
                                best_hi = hv;
                            }
                            if let Some(lv) = w03_low_value(&hand) {
                                best_lo = Some(match best_lo {
                                    Some(o) if o <= lv => o,
                                    _ => lv,
                                });
                            }
                        }
                    }
                }
            }
        }
        highs.push(best_hi);
        lows.push(best_lo);
    }
    let mut out = Vec::new();
    let top = *highs.iter().max().unwrap();
    for (p, &hv) in highs.iter().enumerate() {
        if hv == top {
            out.push(p as i64);
        }
    }
    out.push(-1);
    if let Some(bl) = lows.iter().filter_map(|x| *x).min() {
        for (p, lv) in lows.iter().enumerate() {
            if *lv == Some(bl) {
                out.push(p as i64);
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    // rank r (0=two..12=ace), suit s
    fn c(r: i64, s: i64) -> i64 {
        r * 4 + s
    }

    #[test]
    fn categories() {
        let sf = [c(8, 0), c(9, 0), c(10, 0), c(11, 0), c(12, 0)];
        let wheel_sf = [c(12, 1), c(0, 1), c(1, 1), c(2, 1), c(3, 1)];
        let quads = [c(5, 0), c(5, 1), c(5, 2), c(5, 3), c(0, 0)];
        let fh = [c(5, 0), c(5, 1), c(5, 2), c(0, 3), c(0, 0)];
        let fl = [c(0, 2), c(3, 2), c(5, 2), c(7, 2), c(12, 2)];
        let st = [c(8, 0), c(9, 1), c(10, 0), c(11, 0), c(12, 0)];
        let wheel = [c(12, 1), c(0, 2), c(1, 1), c(2, 1), c(3, 1)];
        let six_st = [c(4, 1), c(0, 2), c(1, 1), c(2, 1), c(3, 1)];
        let trips = [c(5, 0), c(5, 1), c(5, 2), c(1, 3), c(0, 0)];
        let tp = [c(5, 0), c(5, 1), c(4, 2), c(4, 3), c(0, 0)];
        let pair = [c(5, 0), c(5, 1), c(4, 2), c(3, 3), c(0, 0)];
        let hc = [c(5, 0), c(7, 1), c(4, 2), c(3, 3), c(0, 0)];
        let wrap = [c(11, 0), c(12, 1), c(0, 2), c(1, 3), c(2, 0)];
        let order = [sf, wheel_sf, quads, fh, fl, st, six_st, wheel, trips, tp, pair, hc];
        let vals: Vec<u64> = order.iter().map(w03_high_value).collect();
        for i in 1..vals.len() {
            assert!(vals[i - 1] > vals[i], "index {}", i);
        }
        assert_eq!(w03_high_value(&wrap) >> 20, 0);
        // low
        let l1 = [c(6, 0), c(3, 1), c(2, 0), c(1, 0), c(0, 0)]; // 8-5-4-3-2
        let l2 = [c(6, 1), c(4, 1), c(1, 1), c(0, 1), c(12, 1)]; // 8-6-3-2-A
        assert!(w03_low_value(&l1).unwrap() < w03_low_value(&l2).unwrap());
        let l3 = [c(5, 0), c(4, 0), c(3, 0), c(2, 0), c(1, 0)]; // 7-6-5-4-3
        let l4 = [c(6, 2), c(2, 2), c(1, 2), c(0, 2), c(12, 2)]; // 8-4-3-2-A
        assert!(w03_low_value(&l3).unwrap() < w03_low_value(&l4).unwrap());
        assert_eq!(w03_low_value(&[c(7, 0), c(2, 0), c(1, 0), c(0, 0), c(12, 0)]), None);
        assert_eq!(w03_low_value(&[c(0, 1), c(2, 0), c(1, 0), c(0, 0), c(12, 0)]), None);
    }

    #[test]
    fn validation() {
        assert_eq!(omaha_hilo(&[0, 1, 2, 3], &[4, 5, 6, 7, 8]), vec![-2]);
        assert_eq!(omaha_hilo(&[0, 1, 2, 3, 9, 10, 11, 12], &[4, 5, 6, 7]), vec![-2]);
        assert_eq!(omaha_hilo(&[0, 1, 2, 3, 9, 10, 11, 12], &[4, 5, 6, 7, 52]), vec![-2]);
        assert_eq!(omaha_hilo(&[0, 1, 2, 3, 9, 10, 11, -1], &[4, 5, 6, 7, 8]), vec![-2]);
        assert_eq!(omaha_hilo(&[0, 1, 2, 3, 9, 10, 11, 8], &[4, 5, 6, 7, 8]), vec![-2]);
        assert_eq!(omaha_hilo(&[], &[4, 5, 6, 7, 8]), vec![-2]);
    }

    #[test]
    fn deal() {
        // Board: A♠(48) 2(0+1) 3 K Q
        let board = [c(12, 0), c(0, 1), c(1, 2), c(11, 3), c(10, 0)];
        // P0: 4,5 low -> wheel-ish low 5-4-3-2-A, high straight A-5
        let p0 = [c(2, 0), c(3, 1), c(8, 2), c(8, 3)];
        // P1: K,K -> trips kings high; no low
        let p1 = [c(11, 0), c(11, 1), c(9, 2), c(9, 3)];
        let mut hole = Vec::new();
        hole.extend_from_slice(&p0);
        hole.extend_from_slice(&p1);
        assert_eq!(omaha_hilo(&hole, &board), vec![0, -1, 0]);
    }
}
