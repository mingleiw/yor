// Warehouse stock module. See SPEC.md and RULES.md.

/// Shelf capacity: every stock level is in 0..=CAPACITY.
const CAPACITY: i64 = 1_000_000_000;
/// Largest quantity a single restock may add.
const MAX_RESTOCK: i64 = 1_000_000;

/// Index of `item` in a list of `len` levels, or None when out of range.
fn index_of(len: usize, item: i64) -> Option<usize> {
    if item >= 0 && (item as u64) < (len as u64) {
        Some(item as usize)
    } else {
        None
    }
}

fn level_in_range(level: i64) -> bool {
    (0..=CAPACITY).contains(&level)
}

/// True when reserving `qty` from a shelf holding `level` is a valid call.
fn can_reserve(level: i64, qty: i64) -> bool {
    qty >= 1 && qty <= level
}

/// True when restocking `qty` onto a shelf holding `level` is a valid call.
/// The sum is done in i128 so a bad level can never wrap.
fn can_restock(level: i64, qty: i64) -> bool {
    (1..=MAX_RESTOCK).contains(&qty) && (level as i128) + (qty as i128) <= CAPACITY as i128
}

pub fn reserve(stock: &[i64], item: i64, qty: i64) -> Vec<i64> {
    let idx = match index_of(stock.len(), item) {
        Some(i) => i,
        None => panic!("reserve: item out of range"),
    };
    if !can_reserve(stock[idx], qty) {
        panic!("reserve: qty must be in 1..=stock[item]");
    }
    let mut out = stock.to_vec();
    out[idx] -= qty;
    out
}

pub fn restock(stock: &[i64], item: i64, qty: i64) -> Vec<i64> {
    let idx = match index_of(stock.len(), item) {
        Some(i) => i,
        None => panic!("restock: item out of range"),
    };
    if !(1..=MAX_RESTOCK).contains(&qty) {
        panic!("restock: qty must be in 1..=1000000");
    }
    if !can_restock(stock[idx], qty) {
        panic!("restock: result would exceed shelf capacity");
    }
    let mut out = stock.to_vec();
    out[idx] += qty;
    out
}

pub fn total_units(stock: &[i64]) -> i64 {
    let mut sum: i64 = 0;
    for &level in stock {
        if !level_in_range(level) {
            panic!("total_units: stock level out of range");
        }
        // At most 1e9 per level, so this cannot overflow for any list that fits in memory.
        sum += level;
    }
    sum
}

pub fn apply_orders(stock: &[i64], orders: &[i64]) -> Vec<i64> {
    let mut levels = stock.to_vec();
    // chunks_exact drops a trailing incomplete group.
    for group in orders.chunks_exact(3) {
        let (op, item, qty) = (group[0], group[1], group[2]);
        let idx = match index_of(levels.len(), item) {
            Some(i) => i,
            None => continue,
        };
        let level = levels[idx];
        match op {
            0 if can_reserve(level, qty) => levels[idx] = level - qty,
            1 if can_restock(level, qty) => levels[idx] = level + qty,
            _ => {}
        }
    }
    levels
}

pub fn low_items(stock: &[i64], threshold: i64) -> Vec<i64> {
    if !level_in_range(threshold) {
        panic!("low_items: threshold must be in 0..=1000000000");
    }
    let mut out = Vec::new();
    for (i, &level) in stock.iter().enumerate() {
        if !level_in_range(level) {
            panic!("low_items: stock level out of range");
        }
        if level < threshold {
            out.push(i as i64);
        }
    }
    out
}

/// 1 when `d` is not a digit 0..=9, else 0. Computed without a branch on `d`.
fn not_digit(d: i64) -> u64 {
    ((d < 0) as u64) | ((d > 9) as u64)
}

pub fn check_pin(pin: &[i64], given: &[i64]) -> bool {
    if pin.is_empty() {
        panic!("check_pin: pin must not be empty");
    }
    // Validate every value without branching on any single digit; error messages never include digits.
    let mut bad: u64 = 0;
    for &d in pin.iter().chain(given.iter()) {
        bad |= not_digit(d);
    }
    if bad != 0 {
        panic!("check_pin: pin and given must hold only digits 0..9");
    }
    // Compare every position (no early exit): OR together the XOR of each digit pair.
    let mut diff: u64 = (pin.len() != given.len()) as u64;
    for (&p, &g) in pin.iter().zip(given.iter()) {
        diff |= (p ^ g) as u64;
        diff = std::hint::black_box(diff);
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
        assert_eq!(apply_orders(&[5, 2], &[0, 0, 9, 1, 1, 3, 0]), vec![5, 5]);
        assert_eq!(low_items(&[5, 2, 0], 3), vec![1, 2]);
        assert!(check_pin(&[1, 2, 3, 4], &[1, 2, 3, 4]));
        assert!(!check_pin(&[1, 2, 3, 4], &[1, 2, 3]));
    }

    #[test]
    fn reserve_and_restock_edges() {
        let s = vec![5, 2];
        assert_eq!(reserve(&s, 0, 5), vec![0, 2]);
        assert_eq!(s, vec![5, 2]);
        assert_eq!(restock(&[CAPACITY - 1], 0, 1), vec![CAPACITY]);
        assert!(catch_unwind(|| reserve(&[5], 1, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[5], -1, 1)).is_err());
        assert!(catch_unwind(|| reserve(&[5], 0, 0)).is_err());
        assert!(catch_unwind(|| reserve(&[5], 0, 6)).is_err());
        assert!(catch_unwind(|| restock(&[5], 1, 1)).is_err());
        assert!(catch_unwind(|| restock(&[5], 0, 0)).is_err());
        assert!(catch_unwind(|| restock(&[5], 0, MAX_RESTOCK + 1)).is_err());
        assert!(catch_unwind(|| restock(&[CAPACITY], 0, 1)).is_err());
        assert!(catch_unwind(|| restock(&[i64::MAX], 0, 1)).is_err());
    }

    #[test]
    fn totals_and_low_items() {
        assert_eq!(total_units(&[]), 0);
        assert_eq!(total_units(&[CAPACITY, CAPACITY]), 2 * CAPACITY);
        assert!(catch_unwind(|| total_units(&[-1])).is_err());
        assert!(catch_unwind(|| total_units(&[CAPACITY + 1])).is_err());
        assert_eq!(low_items(&[], 5), Vec::<i64>::new());
        assert_eq!(low_items(&[0, 1], 0), Vec::<i64>::new());
        assert!(catch_unwind(|| low_items(&[1], -1)).is_err());
        assert!(catch_unwind(|| low_items(&[1], CAPACITY + 1)).is_err());
        assert!(catch_unwind(|| low_items(&[-1], 5)).is_err());
    }

    #[test]
    fn apply_orders_never_fails() {
        let s = vec![5, CAPACITY - 1];
        let orders = vec![
            i64::MIN, 0, 1, // bad op
            0, i64::MAX, 1, // bad item
            0, -1, 1, // bad item
            0, 0, i64::MIN, // bad qty
            1, 1, i64::MAX, // bad qty
            1, 1, 2, // over capacity
            1, 1, 1, // ok -> CAPACITY
            0, 0, 5, // ok -> 0
            0, 0, 1, // now invalid
            2, 0, 1, // unknown op
            1, // trailing
        ];
        assert_eq!(apply_orders(&s, &orders), vec![0, CAPACITY]);
        assert_eq!(s, vec![5, CAPACITY - 1]);
        assert_eq!(apply_orders(&[], &[0, 0, 1, 1, 0, 1]), Vec::<i64>::new());
        assert_eq!(apply_orders(&[3], &[]), vec![3]);
    }

    #[test]
    fn pin_checks() {
        assert!(!check_pin(&[1, 2, 3, 4], &[1, 2, 3, 5]));
        assert!(!check_pin(&[1, 2, 3, 4], &[0, 2, 3, 4]));
        assert!(!check_pin(&[1, 2], &[1, 2, 0]));
        assert!(!check_pin(&[1], &[]));
        assert!(check_pin(&[0], &[0]));
        assert!(catch_unwind(|| check_pin(&[], &[])).is_err());
        assert!(catch_unwind(|| check_pin(&[10], &[1])).is_err());
        assert!(catch_unwind(|| check_pin(&[1], &[-1])).is_err());
    }
}
