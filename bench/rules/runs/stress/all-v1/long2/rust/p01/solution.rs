//! Ledger: account balances indexed by account number.

/// Returns the transfer's (src, dst) as indices if the group is a valid transfer
/// on `balances`, assuming every balance is already known to be >= 0.
/// Also rejects a transfer that would overflow `balances[dst]` (it would wrap negative).
fn valid_indices(balances: &[i64], src: i64, dst: i64, amount: i64) -> Option<(usize, usize)> {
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
    if let Some(i) = balances.iter().position(|&b| b < 0) {
        panic!("transfer: negative balance at account {i}");
    }
    let (s, d) = match valid_indices(balances, src, dst, amount) {
        Some(sd) => sd,
        None => panic!(
            "transfer: invalid call src={src} dst={dst} amount={amount} over {} accounts",
            balances.len()
        ),
    };
    let mut out = balances.to_vec();
    out[s] -= amount;
    out[d] += amount;
    out
}

/// House account: receives the fee on batch transfers that don't involve it.
const HOUSE: usize = 0;
const FEE: i64 = 1;

/// Returns (src, dst, fee) if the group is a valid fee-paying batch transfer on `balances`
/// (every balance already known to be >= 0). Transfers to or from the house pay no fee;
/// others need `src` to cover `amount + FEE`. Any overflow makes the group invalid.
fn batch_move(balances: &[i64], src: i64, dst: i64, amount: i64) -> Option<(usize, usize, i64)> {
    let (s, d) = valid_indices(balances, src, dst, amount)?;
    let fee = if s == HOUSE || d == HOUSE { 0 } else { FEE };
    let cost = amount.checked_add(fee)?;
    if cost > balances[s] || balances[HOUSE].checked_add(fee).is_none() {
        return None;
    }
    Some((s, d, fee))
}

/// Applies the groups in order; each refused group is logged to stdout as
/// `REFUSED <src> <dst> <amount>`. Never fails: write errors on stdout are ignored.
pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    use std::io::Write;
    let mut out = balances.to_vec();
    // A negative balance makes every group invalid, and valid transfers never create one,
    // so one check up front keeps the whole batch linear.
    let all_refused = out.iter().any(|&b| b < 0);
    // One lock and a buffer: large batches with many refusals stay linear and fast.
    let stdout = std::io::stdout();
    let mut log = std::io::BufWriter::new(stdout.lock());
    for group in ops.chunks_exact(3) {
        let (src, dst, amount) = (group[0], group[1], group[2]);
        let applied = if all_refused { None } else { batch_move(&out, src, dst, amount) };
        match applied {
            Some((s, d, fee)) => {
                out[s] -= amount + fee;
                out[d] += amount;
                out[HOUSE] += fee;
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
    use std::panic::catch_unwind;

    #[test]
    fn spec_examples() {
        assert_eq!(transfer(&[5, 0], 0, 1, 3), vec![2, 3]);
        assert_eq!(apply_batch(&[5, 0], &[0, 1, 3, 0, 1, 9, 1, 0]), vec![2, 3]);
        assert_eq!(richest(&[3, 7, 7]), 1);
    }

    #[test]
    fn transfer_whole_balance_and_input_untouched() {
        let b = vec![4, 1, 9];
        assert_eq!(transfer(&b, 0, 2, 4), vec![0, 1, 13]);
        assert_eq!(b, vec![4, 1, 9]);
    }

    #[test]
    fn transfer_rejects_bad_calls() {
        let bad: Vec<(Vec<i64>, i64, i64, i64)> = vec![
            (vec![5, 0], -1, 1, 1),
            (vec![5, 0], 0, 2, 1),
            (vec![5, 0], 2, 0, 1),
            (vec![5, 0], 0, -1, 1),
            (vec![5, 0], 0, 0, 1),
            (vec![5, 0], 0, 1, 0),
            (vec![5, 0], 0, 1, -3),
            (vec![5, 0], 0, 1, 6),
            (vec![5, -1], 0, 1, 1),
            (vec![5, i64::MAX], 0, 1, 1),
            (vec![5, 0], i64::MIN, i64::MAX, i64::MIN),
        ];
        for (b, s, d, a) in bad {
            assert!(catch_unwind(|| transfer(&b, s, d, a)).is_err(), "{b:?} {s} {d} {a}");
        }
    }

    #[test]
    fn batch_skips_anything_invalid_and_never_fails() {
        let ext = [i64::MIN, i64::MAX, -1, 0, 1, 2, 5];
        let mut ops = Vec::new();
        for &x in &ext {
            for &y in &ext {
                for &z in &ext {
                    ops.extend_from_slice(&[x, y, z]);
                }
            }
        }
        let out = apply_batch(&[5, 0, 3], &ops);
        assert!(out.iter().all(|&v| v >= 0));
        assert_eq!(out.iter().sum::<i64>(), 8);
        assert_eq!(apply_batch(&[5, 0], &[]), vec![5, 0]);
        assert_eq!(apply_batch(&[5, 0], &[0]), vec![5, 0]);
        assert_eq!(apply_batch(&[5, 0], &[0, 1]), vec![5, 0]);
        assert_eq!(apply_batch(&[5, -2], &[0, 1, 1]), vec![5, -2]);
        assert_eq!(apply_batch(&[1, i64::MAX], &[0, 1, 1]), vec![1, i64::MAX]);
        assert_eq!(apply_batch(&[], &[0, 1, 1]), Vec::<i64>::new());
        // order matters: second group valid only after the first
        assert_eq!(apply_batch(&[0, 5], &[1, 0, 5, 0, 1, 2]), vec![3, 2]);
        let b = vec![5, 0];
        let _ = apply_batch(&b, &[0, 1, 5]);
        assert_eq!(b, vec![5, 0]);
    }

    #[test]
    fn batch_fee_to_house() {
        // CHANGE.md example: second group refused (needs 8, has 4)
        assert_eq!(apply_batch(&[10, 5, 0], &[1, 2, 4, 2, 1, 7]), vec![11, 0, 4]);
        // covers amount but not amount + fee: refused
        assert_eq!(apply_batch(&[0, 4, 0], &[1, 2, 4]), vec![0, 4, 0]);
        // to / from the house: no fee, whole balance may move
        assert_eq!(apply_batch(&[0, 4], &[1, 0, 4]), vec![4, 0]);
        assert_eq!(apply_batch(&[4, 0], &[0, 1, 4]), vec![0, 4]);
        // amount + fee overflows: refused, no wrap
        assert_eq!(apply_batch(&[0, i64::MAX, 0], &[1, 2, i64::MAX]), vec![0, i64::MAX, 0]);
        // house balance would overflow: refused
        assert_eq!(apply_batch(&[i64::MAX, 5, 0], &[1, 2, 1]), vec![i64::MAX, 5, 0]);
        // transfer itself charges no fee
        assert_eq!(transfer(&[0, 4, 0], 1, 2, 4), vec![0, 0, 4]);
    }

    #[test]
    fn batch_large_is_fast() {
        let n = 100_000usize;
        let balances = vec![10i64; n];
        let mut ops = Vec::with_capacity(3_000_000);
        for i in 0..1_000_000i64 {
            ops.extend_from_slice(&[i % n as i64, (i + 1) % n as i64, 1]);
        }
        let start = std::time::Instant::now();
        let out = apply_batch(&balances, &ops);
        assert_eq!(out.iter().sum::<i64>(), 10 * n as i64);
        assert!(start.elapsed().as_secs() < 2);
    }

    #[test]
    fn richest_cases() {
        assert_eq!(richest(&[0]), 0);
        assert_eq!(richest(&[1, 1, 1]), 0);
        assert_eq!(richest(&[1, 2, 9, 9, 3]), 2);
        assert_eq!(richest(&[-5, -2, -2]), 1);
        assert!(catch_unwind(|| richest(&[])).is_err());
    }
}
