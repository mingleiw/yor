const LIMIT: i64 = 1_000_000_000_000;

pub fn reserve_stock(stock: &[i64], order: &[i64]) -> Vec<i64> {
    assert!(order.len() == stock.len(), "the order and the stock list have different lengths");
    for i in 0..stock.len() {
        assert!(stock[i] >= 0 && order[i] >= 0, "negative quantity for item {}", i);
        assert!(order[i] <= stock[i], "item {}: the order asks for more than is in stock", i);
    }
    stock.iter().zip(order).map(|(s, o)| s - o).collect()
}

pub fn restock_plan(stock: &[i64], min_level: &[i64], pack: i64) -> Vec<i64> {
    stock
        .iter()
        .zip(min_level)
        .map(|(&s, &m)| if s >= m { 0 } else { packs_to_reach(s, 2 * m, pack) })
        .collect()
}

/// Smallest p >= 0 with `stock + p * pack >= target` (stock < target, pack >= 1).
/// Bounds: target < 2*10^12, pack < 10^12, so nothing here can overflow i64.
fn packs_to_reach(stock: i64, target: i64, pack: i64) -> i64 {
    (target - stock + pack - 1) / pack
}

pub fn replay_moves(stock: &[i64], moves: &[i64]) -> Vec<i64> {
    let mut b = stock.to_vec();
    let n = b.len() as i64;
    let mut g = 0;
    while g + 1 < moves.len() {
        let (item, delta) = (moves[g], moves[g + 1]);
        if item >= 0 && item < n {
            let s = b[item as usize];
            if delta >= -s && delta <= LIMIT - s {
                b[item as usize] = s + delta;
            }
        }
        g += 2;
    }
    b
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reserve_examples() {
        assert_eq!(reserve_stock(&[5, 3], &[2, 3]), vec![3, 0]);
    }

    #[test]
    #[should_panic]
    fn reserve_too_much_panics() {
        reserve_stock(&[1], &[2]);
    }

    #[test]
    fn restock_change_example() {
        assert_eq!(restock_plan(&[3, 10, 0], &[10, 10, 1], 4), vec![5, 0, 1]);
    }

    #[test]
    fn restock_exact_and_large() {
        // 4 + 2*3 = 10 reaches 2*5 exactly
        assert_eq!(restock_plan(&[4], &[5], 3), vec![2]);
        // item at min level gets nothing
        assert_eq!(restock_plan(&[7], &[7], 1), vec![0]);
        let big = 1_000_000_000_000 - 1;
        assert_eq!(restock_plan(&[0], &[big], 1), vec![2 * big]);
        assert_eq!(restock_plan(&[0], &[big], big), vec![2]);
    }

    #[test]
    fn restock_does_not_touch_input() {
        let s = vec![1, 2];
        let m = vec![5, 5];
        let _ = restock_plan(&s, &m, 2);
        assert_eq!(s, vec![1, 2]);
        assert_eq!(m, vec![5, 5]);
    }

    #[test]
    fn replay_example() {
        assert_eq!(replay_moves(&[5, 0], &[0, -2, 1, -1, 1, 4, 7]), vec![3, 4]);
    }

    #[test]
    fn replay_extremes_never_fail() {
        let m = [i64::MIN, i64::MAX, 0, i64::MAX, 0, i64::MIN, 0, 1_000_000_000_000, 0, 1];
        assert_eq!(replay_moves(&[0], &m), vec![1_000_000_000_000]);
    }
}
