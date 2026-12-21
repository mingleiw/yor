use crate::checks::{valid_move, valid_transfer, valid_withdraw};
pub use crate::stats::{richest, total};

pub fn transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Vec<i64> {
    assert!(valid_transfer(balances, src, dst, amount), "invalid transfer");
    // Release builds wrap on overflow; a wrapped credit would turn the balance negative.
    let credited = balances[dst as usize]
        .checked_add(amount)
        .expect("destination balance overflow");
    let mut out = balances.to_vec();
    out[src as usize] -= amount;
    out[dst as usize] = credited;
    out
}

/// Largest amount a batch group may move; bigger amounts are upstream mistakes and are skipped.
const BATCH_MAX_AMOUNT: i64 = 1_000_000;

pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    let mut b = balances.to_vec();
    let mut g = 0;
    while g + 2 < ops.len() {
        let (s, d, a) = (ops[g], ops[g + 1], ops[g + 2]);
        // Balances start >= 0 (SPEC) and every applied group keeps them so, which makes `valid_move`
        // equal to `valid_transfer` here without rescanning all balances per group (keeps this linear).
        if a <= BATCH_MAX_AMOUNT && valid_move(&b, s, d, a) {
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

/// Cash withdrawal (cash desk): returns a new list equal to `balances` except that `amount` has left account
/// `acct`. Same contract as the source side of `transfer`: every balance >= 0, `acct` in range and
/// 1 <= `amount` <= `balances[acct]`; any other call panics ("invalid withdrawal"), like `transfer` does.
/// No batch limit applies (that is `apply_batch` only). `balances` is not modified.
pub fn withdraw(balances: &[i64], acct: i64, amount: i64) -> Vec<i64> {
    assert!(valid_withdraw(balances, acct, amount), "invalid withdrawal");
    let mut out = balances.to_vec();
    // Cannot underflow: 1 <= amount <= out[acct], so the result is in 0..out[acct].
    out[acct as usize] -= amount;
    out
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
        // Batch limit: amounts above one million are skipped, exactly one million is allowed.
        assert_eq!(apply_batch(&[2_000_000, 0], &[0, 1, 1_000_001]), vec![2_000_000, 0]);
        assert_eq!(apply_batch(&[2_000_000, 0], &[0, 1, 1_000_000]), vec![1_000_000, 1_000_000]);
        assert_eq!(apply_batch(&[2_000_000, 0], &[0, 1, 1_000_001, 0, 1, 5]), vec![1_999_995, 5]);
        // transfer itself has no batch limit.
        assert_eq!(transfer(&[2_000_000, 0], 0, 1, 1_000_001), vec![999_999, 1_000_001]);
    }

    #[test]
    fn withdraw_examples_and_refusals() {
        assert_eq!(withdraw(&[5, 0], 0, 3), vec![2, 0]);
        assert_eq!(withdraw(&[5, 0], 0, 5), vec![0, 0]);
        assert_eq!(withdraw(&[2, 7, 1], 1, 7), vec![2, 0, 1]);
        assert_eq!(withdraw(&[i64::MAX], 0, i64::MAX), vec![0]);
        // No batch limit on a single withdrawal.
        assert_eq!(withdraw(&[2_000_000], 0, 1_000_001), vec![999_999]);
        let orig = vec![5, 0];
        let _ = withdraw(&orig, 0, 5);
        assert_eq!(orig, vec![5, 0]);
        assert!(panics(|| withdraw(&[5, 0], 0, 6)));
        assert!(panics(|| withdraw(&[5, 0], 1, 1)));
        assert!(panics(|| withdraw(&[5, 0], 0, 0)));
        assert!(panics(|| withdraw(&[5, 0], 0, -3)));
        assert!(panics(|| withdraw(&[5, 0], 0, i64::MIN)));
        assert!(panics(|| withdraw(&[5, 0], 2, 1)));
        assert!(panics(|| withdraw(&[5, 0], -1, 1)));
        assert!(panics(|| withdraw(&[], 0, 1)));
        assert!(panics(|| withdraw(&[5, -1], 0, 1)));
    }
}
