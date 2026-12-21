/// Checks that a transfer is valid on `balances`; returns the (src, dst) indices if so.
/// Also rejects a transfer whose credit would overflow `dst` (it would wrap negative in release builds).
fn valid_transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Option<(usize, usize)> {
    let n = balances.len() as i64;
    if src < 0 || src >= n || dst < 0 || dst >= n || src == dst || amount < 1 {
        return None;
    }
    let (s, d) = (src as usize, dst as usize);
    if amount > balances[s] || balances[d].checked_add(amount).is_none() {
        return None;
    }
    Some((s, d))
}

pub fn transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Vec<i64> {
    if balances.iter().any(|&b| b < 0) {
        panic!("transfer: negative balance in input");
    }
    let (s, d) = match valid_transfer(balances, src, dst, amount) {
        Some(idx) => idx,
        None => panic!("transfer: invalid call (src={src}, dst={dst}, amount={amount})"),
    };
    let mut out = balances.to_vec();
    out[s] -= amount;
    out[d] += amount;
    out
}

/// Checks that a batch transfer is valid on `balances`, including the house fee.
/// Returns (src, dst, pays_fee). A transfer that touches account 0 pays no fee and only needs to
/// cover `amount`; any other transfer must cover `amount + 1`, and the fee credit must not overflow
/// account 0 (it would wrap negative in release builds), so such a transfer is refused.
fn valid_batch_transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Option<(usize, usize, bool)> {
    let (s, d) = valid_transfer(balances, src, dst, amount)?;
    if s == 0 || d == 0 {
        return Some((s, d, false));
    }
    // s and d are distinct and both non-zero, so account 0 exists here.
    let need = amount.checked_add(1)?;
    if need > balances[s] || balances[0].checked_add(1).is_none() {
        return None;
    }
    Some((s, d, true))
}

pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    use std::io::Write;
    let mut out = balances.to_vec();
    // A valid transfer needs every balance >= 0. Valid transfers keep balances >= 0, so if the
    // input has a negative balance no group can ever be valid; checking once keeps this O(n + m).
    // Every complete group is then refused (and logged); the trailing incomplete group is ignored.
    let all_refused = out.iter().any(|&b| b < 0);
    // Refusals go to stdout. Write errors are ignored so that apply_batch never fails.
    let stdout = std::io::stdout();
    let mut log = std::io::BufWriter::new(stdout.lock());
    for group in ops.chunks_exact(3) {
        let (src, dst, amount) = (group[0], group[1], group[2]);
        let checked = if all_refused { None } else { valid_batch_transfer(&out, src, dst, amount) };
        match checked {
            Some((s, d, true)) => {
                out[s] -= amount + 1;
                out[d] += amount;
                out[0] += 1;
            }
            Some((s, d, false)) => {
                out[s] -= amount;
                out[d] += amount;
            }
            None => {
                let _ = writeln!(log, "REFUSED {src} {dst} {amount}");
            }
        }
    }
    let _ = log.flush();
    out
}

pub fn richest(balances: &[i64]) -> i64 {
    assert!(!balances.is_empty(), "richest: balances must not be empty");
    let mut best = 0;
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

    fn panics<F: FnOnce() -> Vec<i64> + std::panic::UnwindSafe>(f: F) -> bool {
        std::panic::catch_unwind(f).is_err()
    }

    #[test]
    fn spec_examples() {
        assert_eq!(transfer(&[5, 0], 0, 1, 3), vec![2, 3]);
        assert_eq!(apply_batch(&[5, 0], &[0, 1, 3, 0, 1, 9, 1, 0]), vec![2, 3]);
        assert_eq!(richest(&[3, 7, 7]), 1);
    }

    #[test]
    fn transfer_rejects_bad_calls() {
        assert!(panics(|| transfer(&[5, 0], 0, 2, 1)));
        assert!(panics(|| transfer(&[5, 0], -1, 1, 1)));
        assert!(panics(|| transfer(&[5, 0], 0, 0, 1)));
        assert!(panics(|| transfer(&[5, 0], 0, 1, 0)));
        assert!(panics(|| transfer(&[5, 0], 0, 1, -3)));
        assert!(panics(|| transfer(&[5, 0], 0, 1, 6)));
        assert!(panics(|| transfer(&[5, -1], 0, 1, 1)));
        assert!(panics(|| transfer(&[5, 0, -1], 0, 1, 1)));
        assert!(panics(|| transfer(&[5, i64::MAX], 0, 1, 1)));
        assert_eq!(transfer(&[5, 0], 0, 1, 5), vec![0, 5]);
    }

    #[test]
    fn inputs_not_modified() {
        let b = vec![5, 0];
        let _ = transfer(&b, 0, 1, 2);
        let _ = apply_batch(&b, &[0, 1, 2]);
        assert_eq!(b, vec![5, 0]);
    }

    #[test]
    fn apply_batch_never_fails() {
        let b = [10, 0, 3];
        let ops = [i64::MIN, i64::MAX, 1, 0, 1, i64::MIN, 0, 1, i64::MAX, 2, 2, 1, 0, 3, 1, 0, 1];
        assert_eq!(apply_batch(&b, &ops), vec![10, 0, 3]);
        assert_eq!(apply_batch(&b, &[]), vec![10, 0, 3]);
        assert_eq!(apply_batch(&b, &[0]), vec![10, 0, 3]);
        // 0->1 pays no fee; 1->2 needs 4 + 1 = 5 but has 4 (refused); 2->0 needs 7 but has 3 (refused).
        assert_eq!(apply_batch(&b, &[0, 1, 4, 1, 2, 4, 2, 0, 7]), vec![6, 4, 3]);
        assert_eq!(apply_batch(&b, &[0, 1, 4, 1, 2, 3]), vec![7, 0, 6]);
        assert_eq!(apply_batch(&[1, i64::MAX], &[0, 1, 1]), vec![1, i64::MAX]);
        assert_eq!(apply_batch(&[5, -1], &[0, 1, 1]), vec![5, -1]);
        assert_eq!(apply_batch(&[], &[0, 1, 1]), Vec::<i64>::new());
    }

    #[test]
    fn apply_batch_fee() {
        // Change-request example.
        assert_eq!(apply_batch(&[10, 5, 0], &[1, 2, 4, 2, 1, 7]), vec![11, 0, 4]);
        // Exactly covering amount + 1 is allowed; covering only amount is not.
        assert_eq!(apply_batch(&[0, 5, 0], &[1, 2, 4]), vec![1, 0, 4]);
        assert_eq!(apply_batch(&[0, 5, 0], &[1, 2, 5]), vec![0, 5, 0]);
        // Transfers into or out of account 0 pay no fee.
        assert_eq!(apply_batch(&[0, 5], &[1, 0, 5]), vec![5, 0]);
        assert_eq!(apply_batch(&[5, 0], &[0, 1, 5]), vec![0, 5]);
        // amount + 1 overflow and house-account overflow are refused, not wrapped.
        assert_eq!(apply_batch(&[0, i64::MAX, 0], &[1, 2, i64::MAX]), vec![0, i64::MAX, 0]);
        assert_eq!(apply_batch(&[i64::MAX, 5, 0], &[1, 2, 1]), vec![i64::MAX, 5, 0]);
        assert_eq!(apply_batch(&[i64::MAX - 1, 5, 0], &[1, 2, 1]), vec![i64::MAX, 3, 1]);
        // Money is conserved.
        let out = apply_batch(&[3, 9, 4, 0], &[1, 2, 2, 2, 3, 5, 3, 1, 1, 1, 0, 2]);
        assert_eq!(out.iter().sum::<i64>(), 16);
        assert!(out.iter().all(|&b| b >= 0));
    }

    #[test]
    fn apply_batch_large_is_linear() {
        let b = vec![1_000_000i64; 100_000];
        let mut ops = Vec::with_capacity(3_000_000);
        for i in 0..1_000_000i64 {
            ops.extend_from_slice(&[i % 100_000, (i + 1) % 100_000, 1]);
        }
        let out = apply_batch(&b, &ops);
        assert_eq!(out.iter().sum::<i64>(), 100_000 * 1_000_000);
    }

    #[test]
    fn richest_cases() {
        assert_eq!(richest(&[0]), 0);
        assert_eq!(richest(&[1, 2, 3]), 2);
        assert_eq!(richest(&[9, 2, 9]), 0);
        assert_eq!(richest(&[-5, -2, -2]), 1);
    }
}
