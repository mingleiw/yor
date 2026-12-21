pub fn transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Vec<i64> {
    let n = balances.len() as i64;
    assert!(balances.iter().all(|&b| b >= 0), "negative balance");
    assert!(src >= 0 && src < n && dst >= 0 && dst < n && src != dst, "bad account");
    assert!(amount >= 1 && amount <= balances[src as usize], "bad amount");
    // Release builds wrap on overflow; a wrapped credit would turn the balance negative.
    let credited = balances[dst as usize]
        .checked_add(amount)
        .expect("destination balance overflow");
    let mut out = balances.to_vec();
    out[src as usize] -= amount;
    out[dst as usize] = credited;
    out
}

pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    let mut b = balances.to_vec();
    let n = b.len() as i64;
    let mut g = 0;
    while g + 2 < ops.len() {
        let (s, d, a) = (ops[g], ops[g + 1], ops[g + 2]);
        if s >= 0 && s < n && d >= 0 && d < n && s != d && a >= 1 && a <= b[s as usize] {
            // A credit that would overflow is not a valid transfer: skip the group.
            if let Some(credited) = b[d as usize].checked_add(a) {
                b[s as usize] -= a;
                b[d as usize] = credited;
            }
        }
        g += 3;
    }
    b
}

pub fn richest(balances: &[i64]) -> i64 {
    let mut best = 0usize;
    for i in 1..balances.len() {
        // `>=` so the last of several equal maxima wins (largest index on ties).
        if balances[i] >= balances[best] {
            best = i;
        }
    }
    best as i64
}

pub fn total(balances: &[i64]) -> i64 {
    // Checked so an overflowing sum panics instead of wrapping to a wrong (possibly negative) total.
    balances
        .iter()
        .try_fold(0i64, |acc, &b| acc.checked_add(b))
        .expect("total overflows i64")
}

#[cfg(test)]
mod tests {
    use super::*;

    fn panics<F: FnOnce() -> R + std::panic::UnwindSafe, R>(f: F) -> bool {
        std::panic::catch_unwind(f).is_err()
    }

    #[test]
    fn transfer_examples_and_refusals() {
        assert_eq!(transfer(&[5, 0], 0, 1, 3), vec![2, 3]);
        let orig = vec![5, 0];
        let _ = transfer(&orig, 0, 1, 5);
        assert_eq!(orig, vec![5, 0]);
        assert!(panics(|| transfer(&[5, 0], 0, 0, 1)));
        assert!(panics(|| transfer(&[5, 0], 0, 2, 1)));
        assert!(panics(|| transfer(&[5, 0], -1, 1, 1)));
        assert!(panics(|| transfer(&[5, 0], 0, 1, 0)));
        assert!(panics(|| transfer(&[5, 0], 0, 1, 6)));
        assert!(panics(|| transfer(&[5, -1], 0, 1, 1)));
        assert!(panics(|| transfer(&[5, i64::MAX], 0, 1, 1)));
    }

    #[test]
    fn apply_batch_examples_and_skips() {
        assert_eq!(apply_batch(&[5, 0], &[0, 1, 3, 0, 1, 9, 1, 0]), vec![2, 3]);
        assert_eq!(apply_batch(&[], &[i64::MIN, i64::MAX, 1]), Vec::<i64>::new());
        assert_eq!(apply_batch(&[5, 0], &[]), vec![5, 0]);
        assert_eq!(apply_batch(&[5, i64::MAX], &[0, 1, 1]), vec![5, i64::MAX]);
        assert_eq!(apply_batch(&[5, 0], &[0, 1, i64::MIN, 1, 0, i64::MAX]), vec![5, 0]);
    }

    #[test]
    fn richest_largest_index_on_ties() {
        assert_eq!(richest(&[3, 7, 7]), 2);
        assert_eq!(richest(&[7, 3, 7, 1]), 2);
        assert_eq!(richest(&[9, 3]), 0);
        assert_eq!(richest(&[4]), 0);
        assert_eq!(richest(&[0, 0, 0]), 2);
    }

    #[test]
    fn total_sums() {
        assert_eq!(total(&[]), 0);
        assert_eq!(total(&[2, 3, 0]), 5);
        assert_eq!(total(&[i64::MAX, 0]), i64::MAX);
        assert!(panics(|| total(&[i64::MAX, 1])));
    }
}
