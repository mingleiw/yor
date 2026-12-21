const MAX_LEVEL: i64 = 1_000_000_000_000;

/// New stock levels after an order. Panics on an invalid order
/// (length mismatch, negative numbers, or ordering more than is in stock).
pub fn reserve_stock(stock: &[i64], order: &[i64]) -> Vec<i64> {
    if stock.len() != order.len() {
        panic!("reserve_stock: order length {} != stock length {}", order.len(), stock.len());
    }
    stock
        .iter()
        .zip(order.iter())
        .enumerate()
        .map(|(i, (&s, &o))| {
            if s < 0 || o < 0 {
                panic!("reserve_stock: negative number at item {}", i);
            }
            if o > s {
                panic!("reserve_stock: item {} orders {} but only {} in stock", i, o, s);
            }
            s - o
        })
        .collect()
}

/// Number of packs to order per item so stock reaches at least its min level.
pub fn restock_plan(stock: &[i64], min_level: &[i64], pack: i64) -> Vec<i64> {
    stock
        .iter()
        .zip(min_level.iter())
        .map(|(&s, &m)| {
            if s >= m {
                0
            } else {
                // Ceiling division; values are bounded by 10^12 so no overflow.
                let need = m - s;
                (need + pack - 1) / pack
            }
        })
        .collect()
}

/// Final stock levels after applying the valid (item, delta) pairs in order.
pub fn replay_moves(stock: &[i64], moves: &[i64]) -> Vec<i64> {
    let mut levels = stock.to_vec();
    for pair in moves.chunks_exact(2) {
        let (item, delta) = (pair[0], pair[1]);
        if item < 0 || item as u64 >= levels.len() as u64 {
            continue;
        }
        let idx = item as usize;
        if let Some(new_level) = levels[idx].checked_add(delta) {
            if (0..=MAX_LEVEL).contains(&new_level) {
                levels[idx] = new_level;
            }
        }
    }
    levels
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn examples() {
        assert_eq!(reserve_stock(&[5, 3], &[2, 3]), vec![3, 0]);
        assert_eq!(restock_plan(&[3, 10, 0], &[10, 10, 1], 4), vec![2, 0, 1]);
        assert_eq!(replay_moves(&[5, 0], &[0, -2, 1, -1, 1, 4, 7]), vec![3, 4]);
    }

    #[test]
    #[should_panic]
    fn reserve_too_much() {
        reserve_stock(&[1], &[2]);
    }

    #[test]
    #[should_panic]
    fn reserve_len_mismatch() {
        reserve_stock(&[1, 2], &[1]);
    }

    #[test]
    #[should_panic]
    fn reserve_negative() {
        reserve_stock(&[-1], &[-2]);
    }

    #[test]
    fn replay_extremes() {
        let s = [5, 0];
        let out = replay_moves(&s, &[i64::MAX, 1, -1, 1, 0, i64::MAX, 0, i64::MIN, 1, MAX_LEVEL, 1, 1]);
        assert_eq!(out, vec![5, MAX_LEVEL]);
        assert_eq!(s, [5, 0]);
    }

    #[test]
    fn restock_big() {
        assert_eq!(restock_plan(&[0], &[MAX_LEVEL], 1), vec![MAX_LEVEL]);
        assert_eq!(restock_plan(&[0], &[MAX_LEVEL], MAX_LEVEL), vec![1]);
    }
}
