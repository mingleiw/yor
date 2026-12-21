const MAX_LEVEL: i64 = 1_000_000_000_000;

/// New stock after an order. Preconditions (checked, panics if violated):
/// same length, all values >= 0, order[i] <= stock[i].
pub fn reserve_stock(stock: &[i64], order: &[i64]) -> Vec<i64> {
    assert_eq!(stock.len(), order.len(), "reserve_stock: order length must equal stock length");
    stock
        .iter()
        .zip(order.iter())
        .map(|(&s, &o)| {
            assert!(s >= 0 && o >= 0, "reserve_stock: negative value");
            assert!(o <= s, "reserve_stock: order exceeds stock");
            s - o
        })
        .collect()
}

/// Packs to order per item. Preconditions (checked, panics if violated):
/// same length, stock and min_level in 0..10^12, pack in 1..10^12.
pub fn restock_plan(stock: &[i64], min_level: &[i64], pack: i64) -> Vec<i64> {
    assert_eq!(stock.len(), min_level.len(), "restock_plan: min_level length must equal stock length");
    assert!(pack >= 1 && pack < MAX_LEVEL, "restock_plan: pack out of range");
    stock
        .iter()
        .zip(min_level.iter())
        .map(|(&s, &m)| {
            assert!((0..MAX_LEVEL).contains(&s), "restock_plan: stock out of range");
            assert!((0..MAX_LEVEL).contains(&m), "restock_plan: min_level out of range");
            if s >= m {
                0
            } else {
                let deficit = m - s; // in 1..10^12, no overflow
                (deficit + pack - 1) / pack // < 2*10^12, no overflow
            }
        })
        .collect()
}

/// Replay (item, delta) pairs; skip pairs with invalid item or out-of-range result.
pub fn replay_moves(stock: &[i64], moves: &[i64]) -> Vec<i64> {
    let mut levels = stock.to_vec();
    for pair in moves.chunks_exact(2) {
        let (item, delta) = (pair[0], pair[1]);
        if item < 0 || (item as u64) >= levels.len() as u64 {
            continue;
        }
        let idx = item as usize;
        match levels[idx].checked_add(delta) {
            Some(new) if (0..=MAX_LEVEL).contains(&new) => levels[idx] = new,
            _ => {}
        }
    }
    levels
}
