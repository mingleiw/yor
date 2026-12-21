/// Returns the reason a transfer is invalid, or None if it is valid.
/// Also rejects a transfer whose result for `dst` would not fit in i64.
fn transfer_error(balances: &[i64], src: i64, dst: i64, amount: i64) -> Option<&'static str> {
    let n = balances.len() as i64;
    if src < 0 || src >= n {
        return Some("transfer: src out of range");
    }
    if dst < 0 || dst >= n {
        return Some("transfer: dst out of range");
    }
    if src == dst {
        return Some("transfer: src == dst");
    }
    if amount < 1 {
        return Some("transfer: amount < 1");
    }
    if balances.iter().any(|&b| b < 0) {
        return Some("transfer: negative balance");
    }
    if amount > balances[src as usize] {
        return Some("transfer: amount exceeds balances[src]");
    }
    if balances[dst as usize].checked_add(amount).is_none() {
        return Some("transfer: balances[dst] + amount overflows i64");
    }
    None
}

pub fn transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Vec<i64> {
    if let Some(msg) = transfer_error(balances, src, dst, amount) {
        panic!("{}", msg);
    }
    let mut out = balances.to_vec();
    out[src as usize] -= amount;
    out[dst as usize] += amount;
    out
}

pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    let mut cur = balances.to_vec();
    // chunks_exact drops a trailing incomplete group.
    for group in ops.chunks_exact(3) {
        let (src, dst, amount) = (group[0], group[1], group[2]);
        if transfer_error(&cur, src, dst, amount).is_none() {
            cur = transfer(&cur, src, dst, amount);
        }
    }
    cur
}

pub fn richest(balances: &[i64]) -> i64 {
    let mut best = 0usize;
    for (i, &b) in balances.iter().enumerate() {
        if b > balances[best] {
            best = i;
        }
    }
    best as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::panic::catch_unwind;

    #[test]
    fn spec_examples() {
        assert_eq!(transfer(&[5, 0], 0, 1, 3), vec![2, 3]);
        assert_eq!(apply_batch(&[5, 0], &[0, 1, 3, 0, 1, 9, 1, 0]), vec![2, 3]);
        assert_eq!(richest(&[3, 7, 7]), 1);
    }

    #[test]
    fn transfer_full_amount() {
        assert_eq!(transfer(&[5, 1, 2], 0, 2, 5), vec![0, 1, 7]);
    }

    #[test]
    fn transfer_rejects_bad_calls() {
        let bad: Vec<(Vec<i64>, i64, i64, i64)> = vec![
            (vec![5, 0], -1, 1, 1),
            (vec![5, 0], 2, 1, 1),
            (vec![5, 0], 0, 2, 1),
            (vec![5, 0], 0, -1, 1),
            (vec![5, 0], 0, 0, 1),
            (vec![5, 0], 0, 1, 0),
            (vec![5, 0], 0, 1, -3),
            (vec![5, 0], 0, 1, 6),
            (vec![5, -1], 0, 1, 1),
            (vec![5, 0, -2], 0, 1, 1),
            (vec![5, i64::MAX], 0, 1, 1),
            (vec![5, 0], i64::MIN, 1, 1),
            (vec![5, 0], i64::MAX, 1, 1),
        ];
        for (b, s, d, a) in bad {
            let r = catch_unwind(|| transfer(&b, s, d, a));
            assert!(r.is_err(), "expected panic for {:?} {} {} {}", b, s, d, a);
        }
    }

    #[test]
    fn batch_skips_invalid_groups() {
        let ops = [
            0, 0, 1, // same account
            -1, 1, 1, // out of range
            0, 5, 1, // out of range
            0, 1, 0, // zero amount
            0, 1, -4, // negative amount
            i64::MIN, i64::MAX, i64::MIN,
            1, 0, 1, // account 1 has 0
            0, 1, 5, // valid, empties 0
            1, 0, 2, // valid
            7,
        ];
        assert_eq!(apply_batch(&[5, 0], &ops), vec![2, 3]);
        assert_eq!(apply_batch(&[5, i64::MAX], &[0, 1, 1]), vec![5, i64::MAX]);
        assert_eq!(apply_batch(&[4], &[]), vec![4]);
        assert_eq!(apply_batch(&[4, 1], &[0, 1]), vec![4, 1]);
    }

    #[test]
    fn richest_cases() {
        assert_eq!(richest(&[0]), 0);
        assert_eq!(richest(&[1, 9, 3]), 1);
        assert_eq!(richest(&[2, 2, 2]), 0);
        assert_eq!(richest(&[1, 2, 3]), 2);
        assert_eq!(richest(&[0, i64::MAX, i64::MAX]), 1);
    }
}
