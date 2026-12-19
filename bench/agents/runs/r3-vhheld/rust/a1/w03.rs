fn high_key(cards: &[i64; 5]) -> Vec<i64> {
    let mut cnt = [0i64; 13];
    for &c in cards {
        cnt[(c / 4) as usize] += 1;
    }
    let flush = cards.iter().all(|&c| c % 4 == cards[0] % 4);
    // groups sorted by count desc, then rank desc
    let mut groups: Vec<(i64, i64)> = Vec::new();
    for r in (0..13).rev() {
        if cnt[r] > 0 {
            groups.push((cnt[r], r as i64));
        }
    }
    groups.sort_by(|a, b| b.cmp(a));
    let distinct = groups.len() == 5;
    let mut straight_high: Option<i64> = None;
    if distinct {
        let hi = groups[0].1;
        let lo = groups[4].1;
        if hi - lo == 4 {
            straight_high = Some(hi);
        } else if cnt[12] == 1 && cnt[0] == 1 && cnt[1] == 1 && cnt[2] == 1 && cnt[3] == 1 {
            straight_high = Some(3);
        }
    }
    let ranks: Vec<i64> = groups.iter().map(|g| g.1).collect();
    let cat: i64;
    if let Some(h) = straight_high {
        cat = if flush { 8 } else { 4 };
        return vec![cat, h];
    }
    if groups[0].0 == 4 {
        cat = 7;
    } else if groups[0].0 == 3 && groups[1].0 == 2 {
        cat = 6;
    } else if flush {
        cat = 5;
    } else if groups[0].0 == 3 {
        cat = 3;
    } else if groups[0].0 == 2 && groups[1].0 == 2 {
        cat = 2;
    } else if groups[0].0 == 2 {
        cat = 1;
    } else {
        cat = 0;
    }
    let mut k = vec![cat];
    k.extend(ranks);
    k
}

// Some(key) where smaller key is better
fn low_key(cards: &[i64; 5]) -> Option<Vec<i64>> {
    let mut vals: Vec<i64> = cards
        .iter()
        .map(|&c| {
            let r = c / 4;
            if r == 12 {
                1
            } else {
                r + 2
            }
        })
        .collect();
    vals.sort_unstable_by(|a, b| b.cmp(a));
    for i in 0..5 {
        if vals[i] > 8 {
            return None;
        }
        if i > 0 && vals[i] == vals[i - 1] {
            return None;
        }
    }
    Some(vals)
}

pub fn omaha_hilo(hole: &[i64], board: &[i64]) -> Vec<i64> {
    let hl = hole.len();
    if !(hl == 8 || hl == 12 || hl == 16 || hl == 20 || hl == 24) || board.len() != 5 {
        return vec![-2];
    }
    let mut seen = [false; 52];
    for &c in hole.iter().chain(board.iter()) {
        if c < 0 || c > 51 {
            return vec![-2];
        }
        if seen[c as usize] {
            return vec![-2];
        }
        seen[c as usize] = true;
    }
    let np = hl / 4;
    let mut highs: Vec<Vec<i64>> = Vec::new();
    let mut lows: Vec<Option<Vec<i64>>> = Vec::new();
    for p in 0..np {
        let h = &hole[p * 4..p * 4 + 4];
        let mut best_high: Option<Vec<i64>> = None;
        let mut best_low: Option<Vec<i64>> = None;
        for i in 0..4 {
            for j in (i + 1)..4 {
                for a in 0..5 {
                    for b in (a + 1)..5 {
                        for c in (b + 1)..5 {
                            let cards = [h[i], h[j], board[a], board[b], board[c]];
                            let hk = high_key(&cards);
                            if best_high.as_ref().map_or(true, |bh| hk > *bh) {
                                best_high = Some(hk);
                            }
                            if let Some(lk) = low_key(&cards) {
                                if best_low.as_ref().map_or(true, |bl| lk < *bl) {
                                    best_low = Some(lk);
                                }
                            }
                        }
                    }
                }
            }
        }
        highs.push(best_high.unwrap());
        lows.push(best_low);
    }
    let best_h = highs.iter().max().unwrap().clone();
    let mut out: Vec<i64> = (0..np).filter(|&p| highs[p] == best_h).map(|p| p as i64).collect();
    out.push(-1);
    let best_l = lows.iter().filter_map(|x| x.clone()).min();
    if let Some(bl) = best_l {
        for p in 0..np {
            if lows[p].as_ref() == Some(&bl) {
                out.push(p as i64);
            }
        }
    }
    out
}
