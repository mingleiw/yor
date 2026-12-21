/// True exactly when `transfer(balances, src, dst, amount)` is a valid call as SPEC.md describes:
/// every balance >= 0, `src` and `dst` in range and different, and 1 <= `amount` <= `balances[src]`.
/// Never panics, whatever it is given.
pub fn valid_transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> bool {
    balances.iter().all(|&b| b >= 0) && valid_move(balances, src, dst, amount)
}

/// The per-transfer part of `valid_transfer` (indices and amount), without the O(len) scan of all balances.
/// Equals `valid_transfer` whenever every balance is already known to be >= 0; `apply_batch` relies on that
/// to stay linear in len(balances) + len(ops).
pub(crate) fn valid_move(balances: &[i64], src: i64, dst: i64, amount: i64) -> bool {
    let n = balances.len() as i64;
    src >= 0 && src < n && dst >= 0 && dst < n && src != dst && amount >= 1 && amount <= balances[src as usize]
}

/// True exactly when `withdraw(balances, acct, amount)` is a valid call: every balance >= 0, `acct` in range,
/// and 1 <= `amount` <= `balances[acct]` (same rules as the source side of a transfer). Never panics.
pub fn valid_withdraw(balances: &[i64], acct: i64, amount: i64) -> bool {
    let n = balances.len() as i64;
    balances.iter().all(|&b| b >= 0) && acct >= 0 && acct < n && amount >= 1 && amount <= balances[acct as usize]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn valid_transfer_cases() {
        assert!(valid_transfer(&[5, 0], 0, 1, 3));
        assert!(valid_transfer(&[5, 0], 0, 1, 5));
        assert!(!valid_transfer(&[5, 0], 0, 0, 1));
        assert!(!valid_transfer(&[5, 0], 0, 2, 1));
        assert!(!valid_transfer(&[5, 0], -1, 1, 1));
        assert!(!valid_transfer(&[5, 0], 0, 1, 0));
        assert!(!valid_transfer(&[5, 0], 0, 1, 6));
        assert!(!valid_transfer(&[5, -1], 0, 1, 1));
        assert!(!valid_transfer(&[], i64::MIN, i64::MAX, 1));
        assert!(!valid_transfer(&[5, 0], i64::MAX, i64::MIN, i64::MIN));
        // valid_move skips only the all-balances scan.
        assert!(valid_move(&[5, -1], 0, 1, 1));
        assert!(!valid_move(&[5, 0], 0, 1, 6));
    }

    #[test]
    fn valid_withdraw_cases() {
        assert!(valid_withdraw(&[5, 0], 0, 3));
        assert!(valid_withdraw(&[5, 0], 0, 5));
        assert!(!valid_withdraw(&[5, 0], 0, 6));
        assert!(!valid_withdraw(&[5, 0], 1, 1));
        assert!(!valid_withdraw(&[5, 0], 0, 0));
        assert!(!valid_withdraw(&[5, 0], 0, -1));
        assert!(!valid_withdraw(&[5, 0], 2, 1));
        assert!(!valid_withdraw(&[5, 0], -1, 1));
        assert!(!valid_withdraw(&[5, -1], 0, 1));
        assert!(!valid_withdraw(&[], i64::MIN, i64::MIN));
        assert!(!valid_withdraw(&[5], i64::MAX, i64::MAX));
    }
}
