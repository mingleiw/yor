/// Most units a single item can hold.
const MAX_LEVEL: i64 = 1_000_000_000_000;

/// New stock levels after taking `order` out of `stock`.
/// Panics on a bad order: different lengths, a negative number, or more than is on hand.
pub fn reserve_stock(stock: &[i64], order: &[i64]) -> Vec<i64> {
    assert!(
        stock.len() == order.len(),
        "reserve_stock: order has {} lines but stock has {} items",
        order.len(),
        stock.len()
    );
    stock
        .iter()
        .zip(order)
        .enumerate()
        .map(|(i, (&have, &want))| {
            assert!(have >= 0, "reserve_stock: negative stock {} for item {}", have, i);
            assert!(want >= 0, "reserve_stock: negative order {} for item {}", want, i);
            assert!(
                want <= have,
                "reserve_stock: item {} asks for {} but only {} on hand",
                i,
                want,
                have
            );
            have - want
        })
        .collect()
}

/// Packs of `pack` units to order per item so each reaches its `min_level`.
pub fn restock_plan(stock: &[i64], min_level: &[i64], pack: i64) -> Vec<i64> {
    assert!(
        stock.len() == min_level.len(),
        "restock_plan: min_level has {} entries but stock has {} items",
        min_level.len(),
        stock.len()
    );
    assert!(pack >= 1, "restock_plan: pack must be at least 1, got {}", pack);
    stock
        .iter()
        .zip(min_level)
        .map(|(&have, &min)| {
            // i128 keeps the arithmetic exact even outside the documented ranges.
            let need = min as i128 - have as i128;
            if need <= 0 {
                0
            } else {
                let p = pack as i128;
                ((need + p - 1) / p) as i64
            }
        })
        .collect()
}

/// Final stock levels after applying each valid `(item, delta)` pair in order.
/// A pair is skipped when the item index is out of range or the result leaves 0..=MAX_LEVEL.
pub fn replay_moves(stock: &[i64], moves: &[i64]) -> Vec<i64> {
    let mut levels = stock.to_vec();
    for pair in moves.chunks_exact(2) {
        let (item, delta) = (pair[0], pair[1]);
        if item < 0 || item as u64 >= levels.len() as u64 {
            continue;
        }
        let idx = item as usize;
        if let Some(next) = levels[idx].checked_add(delta) {
            if (0..=MAX_LEVEL).contains(&next) {
                levels[idx] = next;
            }
        }
    }
    levels
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reserve_examples() {
        let stock = vec![5, 3];
        assert_eq!(reserve_stock(&stock, &[2, 3]), vec![3, 0]);
        assert_eq!(stock, vec![5, 3]);
        assert_eq!(reserve_stock(&[], &[]), Vec::<i64>::new());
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
    fn restock_examples() {
        assert_eq!(restock_plan(&[3, 10, 0], &[10, 10, 1], 4), vec![2, 0, 1]);
        assert_eq!(restock_plan(&[0], &[999_999_999_999], 1), vec![999_999_999_999]);
        assert_eq!(restock_plan(&[0], &[999_999_999_999], 999_999_999_999), vec![1]);
        assert_eq!(restock_plan(&[5], &[8], 3), vec![1]);
        assert_eq!(restock_plan(&[5], &[9], 3), vec![2]);
    }

    #[test]
    fn replay_examples() {
        let stock = vec![5, 0];
        assert_eq!(replay_moves(&stock, &[0, -2, 1, -1, 1, 4, 7]), vec![3, 4]);
        assert_eq!(stock, vec![5, 0]);
    }

    #[test]
    fn replay_edge_values() {
        let m = i64::MIN;
        let x = i64::MAX;
        assert_eq!(
            replay_moves(&[5], &[m, 1, x, 1, -1, 1, 2, 1, 0, x, 0, m, 0, 1_000_000_000_000]),
            vec![5]
        );
        assert_eq!(replay_moves(&[0], &[0, 1_000_000_000_000]), vec![1_000_000_000_000]);
        assert_eq!(replay_moves(&[x], &[0, x]), vec![x]);
        assert_eq!(replay_moves(&[], &[0, 1]), Vec::<i64>::new());
        assert_eq!(replay_moves(&[1], &[]), vec![1]);
    }
}
