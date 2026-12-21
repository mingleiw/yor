/// Most units one item can hold (Ticket 3: was 10^12).
const MAX_LEVEL: i128 = 1_000_000_000;
/// Most packs a supplier takes for one item per order (Ticket 1).
const MAX_PACKS: i64 = 50;

/// New stock levels after taking `order` from `stock`.
/// Panics on a bad order: different lengths, a negative number, or a line
/// asking for more than is in stock (RULES.md). The caller's lists are untouched.
pub fn reserve_stock(stock: &[i64], order: &[i64]) -> Vec<i64> {
    assert!(
        stock.len() == order.len(),
        "reserve_stock: order has {} lines but stock has {}",
        order.len(),
        stock.len()
    );
    stock
        .iter()
        .zip(order)
        .enumerate()
        .map(|(i, (&have, &want))| {
            assert!(have >= 0, "reserve_stock: negative stock {} at item {}", have, i);
            assert!(want >= 0, "reserve_stock: negative order {} at item {}", want, i);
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

/// Packs of `pack` units to order per item, capped at MAX_PACKS. Deterministic.
pub fn restock_plan(stock: &[i64], min_level: &[i64], pack: i64) -> Vec<i64> {
    stock
        .iter()
        .zip(min_level)
        .map(|(&have, &min)| packs_needed(have, min, pack))
        .collect()
}

/// Smallest p with have + p * pack >= min, capped at MAX_PACKS (0 if already enough).
fn packs_needed(have: i64, min: i64, pack: i64) -> i64 {
    let shortfall = min as i128 - have as i128;
    if shortfall <= 0 || pack <= 0 {
        return 0;
    }
    let pack = pack as i128;
    let packs = (shortfall + pack - 1) / pack;
    packs.min(MAX_PACKS as i128) as i64
}

/// Final levels after applying the `(item, delta)` pairs in `moves`.
/// A pair with a bad item index, or one that would go above MAX_LEVEL, is skipped;
/// one that would go below 0 sets the level to 0 (shrinkage, Ticket 2).
/// A trailing unpaired number is ignored. Never panics; O(len(stock) + len(moves)).
pub fn replay_moves(stock: &[i64], moves: &[i64]) -> Vec<i64> {
    let mut levels = stock.to_vec();
    for pair in moves.chunks_exact(2) {
        let (item, delta) = (pair[0], pair[1]);
        if item < 0 || item as u64 >= levels.len() as u64 {
            continue;
        }
        let idx = item as usize;
        let next = levels[idx] as i128 + delta as i128;
        if next > MAX_LEVEL {
            continue;
        }
        levels[idx] = next.max(0) as i64;
    }
    levels
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reserve_examples() {
        let stock = vec![5, 3];
        let order = vec![2, 3];
        assert_eq!(reserve_stock(&stock, &order), vec![3, 0]);
        assert_eq!(stock, vec![5, 3]);
        assert_eq!(reserve_stock(&[], &[]), Vec::<i64>::new());
    }

    #[test]
    #[should_panic]
    fn reserve_too_much_panics() {
        reserve_stock(&[5, 3], &[2, 4]);
    }

    #[test]
    #[should_panic]
    fn reserve_length_mismatch_panics() {
        reserve_stock(&[5, 3], &[2]);
    }

    #[test]
    #[should_panic]
    fn reserve_negative_order_panics() {
        reserve_stock(&[5, 3], &[-1, 0]);
    }

    #[test]
    #[should_panic]
    fn reserve_negative_stock_panics() {
        reserve_stock(&[-5, 3], &[0, 0]);
    }

    #[test]
    fn restock_examples() {
        assert_eq!(restock_plan(&[3, 10, 0], &[10, 10, 1], 4), vec![2, 0, 1]);
        assert_eq!(restock_plan(&[0], &[1_000_000_000_000 - 1], 1), vec![50]);
        assert_eq!(restock_plan(&[0], &[200], 4), vec![50]);
        assert_eq!(restock_plan(&[0], &[204], 4), vec![50]);
        assert_eq!(restock_plan(&[0], &[196], 4), vec![49]);
        // deterministic
        assert_eq!(restock_plan(&[1, 2], &[9, 9], 3), restock_plan(&[1, 2], &[9, 9], 3));
    }

    #[test]
    fn replay_examples() {
        // Ticket 2: the (1, -1) pair now clamps item 1 to 0 instead of being skipped.
        let stock = vec![5, 0];
        assert_eq!(replay_moves(&stock, &[0, -2, 1, -1, 1, 4, 7]), vec![3, 4]);
        assert_eq!(stock, vec![5, 0]);
        assert_eq!(replay_moves(&[5], &[0, -10]), vec![0]);
        assert_eq!(replay_moves(&[5], &[0, 1_000_000_000]), vec![5]);
        assert_eq!(replay_moves(&[5], &[0, 999_999_995]), vec![1_000_000_000]);
        assert_eq!(replay_moves(&[5], &[i64::MAX, 1, -1, 1, 1, 1]), vec![5]);
        assert_eq!(replay_moves(&[5], &[0, i64::MAX, 0, i64::MIN]), vec![0]);
        assert_eq!(replay_moves(&[], &[0, 1]), Vec::<i64>::new());
        assert_eq!(replay_moves(&[7], &[]), vec![7]);
    }
}
