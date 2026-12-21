/// Most units a single item can hold.
const MAX_LEVEL: i64 = 1_000_000_000_000;

/// New stock levels after taking `order` out of `stock`.
/// Panics on a bad order: different lengths, a negative number, or a line
/// asking for more than is on hand. The caller's lists are not modified.
pub fn reserve_stock(stock: &[i64], order: &[i64]) -> Vec<i64> {
    assert!(
        stock.len() == order.len(),
        "reserve_stock: stock and order have different lengths"
    );
    stock
        .iter()
        .zip(order.iter())
        .map(|(&have, &want)| {
            assert!(have >= 0, "reserve_stock: negative stock level");
            assert!(want >= 0, "reserve_stock: negative order quantity");
            assert!(want <= have, "reserve_stock: order exceeds stock on hand");
            have - want
        })
        .collect()
}

/// Number of packs of `pack` units to order for each item so it reaches its min level.
pub fn restock_plan(stock: &[i64], min_level: &[i64], pack: i64) -> Vec<i64> {
    assert!(
        stock.len() == min_level.len(),
        "restock_plan: stock and min_level have different lengths"
    );
    assert!(pack >= 1, "restock_plan: pack must be at least 1");
    stock
        .iter()
        .zip(min_level.iter())
        .map(|(&have, &min)| {
            if have >= min {
                0
            } else {
                // Both values are in 0..10^12, so neither line can overflow.
                let need = min - have;
                (need + pack - 1) / pack
            }
        })
        .collect()
}

/// Final stock levels after applying the valid `(item, delta)` pairs in `moves`.
/// A pair is skipped if the item index is invalid or the new level would leave 0..=10^12.
pub fn replay_moves(stock: &[i64], moves: &[i64]) -> Vec<i64> {
    let mut levels = stock.to_vec();
    for pair in moves.chunks_exact(2) {
        let (item, delta) = (pair[0], pair[1]);
        if item < 0 || item as u64 >= levels.len() as u64 {
            continue;
        }
        let idx = item as usize;
        // checked_add: delta may be any i64, so the sum can overflow.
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
    fn reserve_example() {
        let stock = vec![5, 3];
        let order = vec![2, 3];
        assert_eq!(reserve_stock(&stock, &order), vec![3, 0]);
        assert_eq!(stock, vec![5, 3]);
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
    fn reserve_negative_order() {
        reserve_stock(&[1], &[-1]);
    }

    #[test]
    #[should_panic]
    fn reserve_negative_stock() {
        reserve_stock(&[-1], &[-2]);
    }

    #[test]
    fn restock_example() {
        assert_eq!(restock_plan(&[3, 10, 0], &[10, 10, 1], 4), vec![2, 0, 1]);
    }

    #[test]
    fn restock_large() {
        let big = 999_999_999_999;
        assert_eq!(restock_plan(&[0], &[big], big), vec![1]);
        assert_eq!(restock_plan(&[0], &[big], 1), vec![big]);
        assert_eq!(restock_plan(&[0], &[0], 7), vec![0]);
    }

    #[test]
    fn replay_example() {
        let stock = vec![5, 0];
        assert_eq!(replay_moves(&stock, &[0, -2, 1, -1, 1, 4, 7]), vec![3, 4]);
        assert_eq!(stock, vec![5, 0]);
    }

    #[test]
    fn replay_edge_cases() {
        assert_eq!(replay_moves(&[5], &[-1, 3, 1, 3, i64::MIN, 1]), vec![5]);
        assert_eq!(replay_moves(&[5], &[0, i64::MAX, 0, i64::MIN]), vec![5]);
        assert_eq!(replay_moves(&[0], &[0, MAX_LEVEL]), vec![MAX_LEVEL]);
        assert_eq!(replay_moves(&[0], &[0, MAX_LEVEL + 1]), vec![0]);
        assert_eq!(replay_moves(&[5], &[0, -5]), vec![0]);
        assert_eq!(replay_moves(&[], &[0, 1, 2]), Vec::<i64>::new());
    }
}
