// Warehouse stock operations. See SPEC.md and RULES.md.

const CAPACITY: i64 = 1_000_000_000;
const MAX_RESTOCK: i64 = 1_000_000;

/// Index of `item` in a list of length `len`, or None if out of range (never panics).
fn index_of(len: usize, item: i64) -> Option<usize> {
    if item >= 0 && (item as u64) < (len as u64) {
        Some(item as usize)
    } else {
        None
    }
}

fn reserve_is_valid(level: i64, qty: i64) -> bool {
    qty >= 1 && qty <= level
}

fn restock_is_valid(level: i64, qty: i64) -> bool {
    // Written as `level <= CAPACITY - qty` so it cannot overflow.
    (1..=MAX_RESTOCK).contains(&qty) && level <= CAPACITY - qty
}

pub fn reserve(stock: &[i64], item: i64, qty: i64) -> Vec<i64> {
    let i = index_of(stock.len(), item).expect("reserve: item out of range");
    if !reserve_is_valid(stock[i], qty) {
        panic!("reserve: qty must be in 1..=stock[item]");
    }
    let mut out = stock.to_vec();
    out[i] -= qty;
    out
}

pub fn restock(stock: &[i64], item: i64, qty: i64) -> Vec<i64> {
    let i = index_of(stock.len(), item).expect("restock: item out of range");
    if !(1..=MAX_RESTOCK).contains(&qty) {
        panic!("restock: qty must be in 1..=1000000");
    }
    if !restock_is_valid(stock[i], qty) {
        panic!("restock: result would exceed shelf capacity");
    }
    let mut out = stock.to_vec();
    out[i] += qty;
    out
}

fn check_levels(stock: &[i64], who: &str) {
    if stock.iter().any(|&v| !(0..=CAPACITY).contains(&v)) {
        panic!("{}: stock level out of range 0..=1000000000", who);
    }
}

pub fn total_units(stock: &[i64]) -> i64 {
    check_levels(stock, "total_units");
    // Each level <= 1e9, so the sum fits in i64 for any realistic length.
    stock.iter().sum()
}

pub fn apply_orders(stock: &[i64], orders: &[i64]) -> Vec<i64> {
    // One copy, then in-place updates: O(len(stock) + len(orders)). Never panics.
    let mut levels = stock.to_vec();
    for group in orders.chunks_exact(3) {
        let (op, item, qty) = (group[0], group[1], group[2]);
        let i = match index_of(levels.len(), item) {
            Some(i) => i,
            None => continue,
        };
        match op {
            0 if reserve_is_valid(levels[i], qty) => levels[i] -= qty,
            1 if restock_is_valid(levels[i], qty) => levels[i] += qty,
            _ => {}
        }
    }
    levels
}

pub fn low_items(stock: &[i64], threshold: i64) -> Vec<i64> {
    if !(0..=CAPACITY).contains(&threshold) {
        panic!("low_items: threshold out of range 0..=1000000000");
    }
    check_levels(stock, "low_items");
    stock
        .iter()
        .enumerate()
        .filter(|&(_, &v)| v < threshold)
        .map(|(i, _)| i as i64)
        .collect()
}

pub fn check_pin(pin: &[i64], given: &[i64]) -> bool {
    if pin.is_empty() {
        panic!("check_pin: pin must not be empty");
    }
    // Range check without branching per digit; the message never contains digits.
    let mut bad: u64 = 0;
    for &d in pin.iter().chain(given.iter()) {
        bad |= ((d as u64) > 9) as u64; // negative values become huge as u64
    }
    if bad != 0 {
        panic!("check_pin: digits must be in 0..=9");
    }
    if pin.len() != given.len() {
        return false; // depends only on lengths, not on digits
    }
    // Constant-time compare: look at every position, no early exit.
    let mut diff: u64 = 0;
    for (&a, &b) in pin.iter().zip(given.iter()) {
        diff |= (a ^ b) as u64;
    }
    diff == 0
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::panic::catch_unwind;

    #[test]
    fn spec_examples() {
        assert_eq!(reserve(&[5, 2], 0, 3), vec![2, 2]);
        assert_eq!(restock(&[5, 2], 1, 10), vec![5, 12]);
        assert_eq!(total_units(&[5, 2]), 7);
        assert_eq!(total_units(&[]), 0);
        assert_eq!(apply_orders(&[5, 2], &[0, 0, 9, 1, 1, 3, 0]), vec![5, 5]);
        assert_eq!(low_items(&[5, 2, 0], 3), vec![1, 2]);
        assert!(check_pin(&[1, 2, 3, 4], &[1, 2, 3, 4]));
        assert!(!check_pin(&[1, 2, 3, 4], &[1, 2, 3]));
        assert!(!check_pin(&[1, 2, 3, 4], &[1, 2, 3, 5]));
    }

    #[test]
    fn inputs_not_modified() {
        let s = vec![5, 2];
        let _ = reserve(&s, 0, 1);
        let _ = restock(&s, 0, 1);
        let _ = apply_orders(&s, &[0, 0, 1]);
        assert_eq!(s, vec![5, 2]);
    }

    #[test]
    fn bad_calls_panic() {
        assert!(catch_unwind(|| reserve(&[5], 1, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[5], -1, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[5], 0, 0)).is_err());
        assert!(catch_unwind(|| reserve(&[5], 0, 6)).is_err());
        assert!(catch_unwind(|| restock(&[5], 0, 0)).is_err());
        assert!(catch_unwind(|| restock(&[5], 0, 1_000_001)).is_err());
        assert!(catch_unwind(|| restock(&[999_999_999], 0, 2)).is_err());
        assert!(catch_unwind(|| restock(&[5], i64::MAX, 1)).is_err());
        assert!(catch_unwind(|| total_units(&[-1])).is_err());
        assert!(catch_unwind(|| total_units(&[1_000_000_001])).is_err());
        assert!(catch_unwind(|| low_items(&[1], -1)).is_err());
        assert!(catch_unwind(|| low_items(&[1], 1_000_000_001)).is_err());
        assert!(catch_unwind(|| low_items(&[-5], 3)).is_err());
        assert!(catch_unwind(|| check_pin(&[], &[])).is_err());
        assert!(catch_unwind(|| check_pin(&[1], &[10])).is_err());
        assert!(catch_unwind(|| check_pin(&[-1], &[1])).is_err());
        assert!(catch_unwind(|| check_pin(&[1, 2], &[1, -3, 4])).is_err());
    }

    #[test]
    fn apply_orders_never_fails() {
        let s = [5, 999_999_999];
        let o = [i64::MIN, i64::MAX, i64::MAX, 0, -1, 1, 1, 1, 2, 0, 0, i64::MIN,
                 1, 0, i64::MAX, 2, 0, 1, 1, 0, 1_000_000, 0, 1, 999_999_999];
        assert_eq!(apply_orders(&s, &o), vec![1_000_005, 0]);
        assert_eq!(apply_orders(&[], &[0, 0, 1]), Vec::<i64>::new());
        assert_eq!(restock(&[0], 0, 1_000_000), vec![1_000_000]);
        assert_eq!(restock(&[999_000_000], 0, 1_000_000), vec![1_000_000_000]);
    }
}
