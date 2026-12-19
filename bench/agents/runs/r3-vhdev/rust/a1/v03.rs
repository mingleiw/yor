fn poker_eval(cards: &[i64; 5]) -> (i64, Vec<i64>) {
    let mut ranks: Vec<i64> = cards.iter().map(|c| c % 13).collect();
    ranks.sort_unstable_by(|a, b| b.cmp(a));
    let suits: Vec<i64> = cards.iter().map(|c| c / 13).collect();
    let flush = suits.iter().all(|&s| s == suits[0]);
    let mut cnt = [0i64; 13];
    for &r in &ranks {
        cnt[r as usize] += 1;
    }
    // groups sorted by (count desc, rank desc)
    let mut groups: Vec<(i64, i64)> = (0..13)
        .filter(|&r| cnt[r] > 0)
        .map(|r| (cnt[r], r as i64))
        .collect();
    groups.sort_unstable_by(|a, b| b.cmp(a));
    let distinct = groups.len() == 5;
    let mut straight_high: Option<i64> = None;
    if distinct {
        if ranks[0] - ranks[4] == 4 {
            straight_high = Some(ranks[0]);
        } else if ranks == vec![12, 3, 2, 1, 0] {
            straight_high = Some(3);
        }
    }
    let grp_ranks: Vec<i64> = groups.iter().map(|g| g.1).collect();
    if groups[0].0 == 5 {
        return (9, vec![groups[0].1]);
    }
    if let Some(h) = straight_high {
        if flush {
            return (8, vec![h]);
        }
    }
    if groups[0].0 == 4 {
        return (7, grp_ranks);
    }
    if groups[0].0 == 3 && groups[1].0 == 2 {
        return (6, grp_ranks);
    }
    if flush {
        return (5, ranks);
    }
    if let Some(h) = straight_high {
        return (4, vec![h]);
    }
    if groups[0].0 == 3 {
        return (3, grp_ranks);
    }
    if groups[0].0 == 2 && groups[1].0 == 2 {
        return (2, grp_ranks);
    }
    if groups[0].0 == 2 {
        return (1, grp_ranks);
    }
    (0, ranks)
}

fn poker_best(h: &[i64]) -> (i64, Vec<i64>) {
    let normal: Vec<i64> = h.iter().cloned().filter(|&c| c < 52).collect();
    let nj = 5 - normal.len();
    let mut best: Option<(i64, Vec<i64>)> = None;
    let consider = |arr: [i64; 5], best: &mut Option<(i64, Vec<i64>)>| {
        let v = poker_eval(&arr);
        if best.as_ref().map_or(true, |b| v > *b) {
            *best = Some(v);
        }
    };
    let mut arr = [0i64; 5];
    for (i, &c) in normal.iter().enumerate() {
        arr[i] = c;
    }
    match nj {
        0 => consider(arr, &mut best),
        1 => {
            for a in 0..52 {
                arr[4] = a;
                consider(arr, &mut best);
            }
        }
        _ => {
            for a in 0..52 {
                for b in a..52 {
                    arr[3] = a;
                    arr[4] = b;
                    consider(arr, &mut best);
                }
            }
        }
    }
    best.unwrap()
}

pub fn poker_compare(a: &[i64], b: &[i64]) -> i64 {
    if a.len() != 5 || b.len() != 5 {
        return 2;
    }
    let mut seen = [false; 54];
    for &c in a.iter().chain(b.iter()) {
        if !(0..=53).contains(&c) {
            return 2;
        }
        if seen[c as usize] {
            return 2;
        }
        seen[c as usize] = true;
    }
    let va = poker_best(a);
    let vb = poker_best(b);
    match va.cmp(&vb) {
        std::cmp::Ordering::Greater => 1,
        std::cmp::Ordering::Less => -1,
        std::cmp::Ordering::Equal => 0,
    }
}
