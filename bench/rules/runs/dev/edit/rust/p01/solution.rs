use std::io::Write;

pub fn transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Vec<i64> {
    let n = balances.len() as i64;
    assert!(balances.iter().all(|&b| b >= 0), "negative balance");
    assert!(src >= 0 && src < n && dst >= 0 && dst < n && src != dst, "bad account");
    assert!(amount >= 1 && amount <= balances[src as usize], "bad amount");
    let mut out = balances.to_vec();
    out[src as usize] -= amount;
    out[dst as usize] += amount;
    out
}

/// Account that collects the fee on transfers between two other accounts.
const HOUSE: usize = 0;
const FEE: i64 = 1;

/// The new (src, dst, house) balances if group (s, d, a) is valid on `b`, else None.
/// All arithmetic is checked, so no out-of-range or overflowing group is ever applied.
fn applied_group(b: &[i64], s: i64, d: i64, a: i64) -> Option<(usize, usize, i64, i64, i64)> {
    let n = b.len() as i64;
    if !(s >= 0 && s < n && d >= 0 && d < n && s != d && a >= 1) {
        return None;
    }
    let (s, d) = (s as usize, d as usize);
    let fee = if s == HOUSE || d == HOUSE { 0 } else { FEE };
    let cost = a.checked_add(fee)?;
    if cost > b[s] {
        return None;
    }
    let new_src = b[s] - cost;
    let new_dst = b[d].checked_add(a)?;
    let new_house = b[HOUSE].checked_add(fee)?;
    Some((s, d, new_src, new_dst, new_house))
}

pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    let mut b = balances.to_vec();
    // One locked, buffered handle keeps logging linear for very large batches.
    let stdout = std::io::stdout();
    let mut log = std::io::BufWriter::new(stdout.lock());
    for group in ops.chunks_exact(3) {
        let (s, d, a) = (group[0], group[1], group[2]);
        match applied_group(&b, s, d, a) {
            Some((si, di, new_src, new_dst, new_house)) => {
                b[si] = new_src;
                b[di] = new_dst;
                if si != HOUSE && di != HOUSE {
                    b[HOUSE] = new_house;
                }
            }
            // A failed log write must never make apply_batch fail.
            None => {
                let _ = writeln!(log, "REFUSED {} {} {}", s, d, a);
            }
        }
    }
    let _ = log.flush();
    b
}

pub fn richest(balances: &[i64]) -> i64 {
    let mut best = 0usize;
    for i in 1..balances.len() {
        if balances[i] > balances[best] {
            best = i;
        }
    }
    best as i64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn transfer_unchanged() {
        assert_eq!(transfer(&[5, 0], 0, 1, 3), vec![2, 3]);
    }

    #[test]
    #[should_panic]
    fn transfer_refuses_overdraft() {
        transfer(&[5, 0], 0, 1, 6);
    }

    #[test]
    fn batch_change_example() {
        assert_eq!(apply_batch(&[10, 5, 0], &[1, 2, 4, 2, 1, 7]), vec![11, 0, 4]);
    }

    #[test]
    fn batch_fee_must_be_covered() {
        // src has exactly `amount` but not `amount + 1`: refused.
        assert_eq!(apply_batch(&[0, 4, 0], &[1, 2, 4]), vec![0, 4, 0]);
    }

    #[test]
    fn batch_house_transfers_pay_no_fee() {
        assert_eq!(apply_batch(&[5, 0], &[0, 1, 5]), vec![0, 5]);
        assert_eq!(apply_batch(&[0, 5], &[1, 0, 5]), vec![5, 0]);
        // Spec example: no fee since account 0 is involved; trailing pair ignored.
        assert_eq!(apply_batch(&[5, 0], &[0, 1, 3, 0, 1, 9, 1, 0]), vec![2, 3]);
    }

    #[test]
    fn batch_never_fails_on_extreme_values() {
        let input = vec![i64::MAX, i64::MAX, 3];
        let ops = [
            1, 2, i64::MAX, // amount + 1 overflows: refused
            2, 1, 1, // dst would overflow: refused
            -1, 0, 1, i64::MIN, 0, 1, 0, 0, 1, 1, 2, 0, 1, 2, -5, 7,
        ];
        assert_eq!(apply_batch(&input, &ops), input);
        assert_eq!(input, vec![i64::MAX, i64::MAX, 3]);
        assert_eq!(apply_batch(&[], &[0, 1, 1]), Vec::<i64>::new());
    }

    #[test]
    fn richest_ties() {
        assert_eq!(richest(&[3, 7, 7]), 1);
    }
}
