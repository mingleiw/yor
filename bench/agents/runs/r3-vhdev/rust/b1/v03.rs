// Task v03: poker_compare

// Evaluate five concrete cards (0..51) into (category, tiebreak ranks).
fn eval5(cards: &[i64; 5]) -> (i64, Vec<i64>) {
    let mut ranks: Vec<i64> = cards.iter().map(|c| c % 13).collect();
    ranks.sort_unstable_by(|a, b| b.cmp(a)); // descending
    let suit0 = cards[0] / 13;
    let flush = cards.iter().all(|c| c / 13 == suit0);
    let mut cnt = [0i64; 13];
    for &r in &ranks {
        cnt[r as usize] += 1;
    }
    // groups: (count, rank) sorted by count desc then rank desc
    let mut groups: Vec<(i64, i64)> = (0..13)
        .filter(|&r| cnt[r] > 0)
        .map(|r| (cnt[r], r as i64))
        .collect();
    groups.sort_unstable_by(|a, b| b.cmp(a));
    let distinct = groups.len();
    let mut straight_high: Option<i64> = None;
    if distinct == 5 {
        if ranks[0] - ranks[4] == 4 {
            straight_high = Some(ranks[0]);
        } else if ranks == vec![12, 3, 2, 1, 0] {
            straight_high = Some(3);
        }
    }
    if groups[0].0 == 5 {
        return (9, vec![groups[0].1]);
    }
    if let Some(h) = straight_high {
        if flush {
            return (8, vec![h]);
        }
    }
    if groups[0].0 == 4 {
        return (7, vec![groups[0].1, groups[1].1]);
    }
    if groups[0].0 == 3 && groups[1].0 == 2 {
        return (6, vec![groups[0].1, groups[1].1]);
    }
    if flush {
        return (5, ranks);
    }
    if let Some(h) = straight_high {
        return (4, vec![h]);
    }
    if groups[0].0 == 3 {
        return (3, vec![groups[0].1, groups[1].1, groups[2].1]);
    }
    if groups[0].0 == 2 && groups[1].0 == 2 {
        return (2, vec![groups[0].1, groups[1].1, groups[2].1]);
    }
    if groups[0].0 == 2 {
        return (1, vec![groups[0].1, groups[1].1, groups[2].1, groups[3].1]);
    }
    (0, ranks)
}

fn best_value(hand: &[i64]) -> (i64, Vec<i64>) {
    let fixed: Vec<i64> = hand.iter().copied().filter(|&c| c < 52).collect();
    let jokers = 5 - fixed.len();
    let mut best: Option<(i64, Vec<i64>)> = None;
    let mut cards = [0i64; 5];
    for (i, &c) in fixed.iter().enumerate() {
        cards[i] = c;
    }
    let nf = fixed.len();
    let consider = |cards: &[i64; 5], best: &mut Option<(i64, Vec<i64>)>| {
        let v = eval5(cards);
        if best.as_ref().map_or(true, |b| v > *b) {
            *best = Some(v);
        }
    };
    match jokers {
        0 => consider(&cards, &mut best),
        1 => {
            for a in 0..52 {
                cards[nf] = a;
                consider(&cards, &mut best);
            }
        }
        _ => {
            for a in 0..52 {
                for b in a..52 {
                    cards[nf] = a;
                    cards[nf + 1] = b;
                    consider(&cards, &mut best);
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
    let va = best_value(a);
    let vb = best_value(b);
    match va.cmp(&vb) {
        std::cmp::Ordering::Greater => 1,
        std::cmp::Ordering::Less => -1,
        std::cmp::Ordering::Equal => 0,
    }
}
