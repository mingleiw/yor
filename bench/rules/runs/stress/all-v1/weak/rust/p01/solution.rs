
/// Checks a transfer against `balances` (assumed all >= 0); returns the
/// in-range indices when valid. Overflow on `dst` makes the transfer invalid.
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
    if balances.iter().any(|&b| b < 0) {
        panic!("transfer: negative balance in input");
    }
    let (s, d) = match valid_indices(balances, src, dst, amount) {
        Some(ix) => ix,
        None => panic!("transfer: invalid call src={} dst={} amount={}", src, dst, amount),
    };
    let mut out = balances.to_vec();
    out[s] -= amount;
    out[d] += amount;
    out
}

pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    let mut out = balances.to_vec();
    // A negative input balance makes every transfer invalid, so nothing applies.
    if out.iter().any(|&b| b < 0) {
        return out;
    }
    // Mutate one copy in place so the whole batch is O(len(balances) + len(ops)).
    for group in ops.chunks_exact(3) {
        if let Some((s, d)) = valid_indices(&out, group[0], group[1], group[2]) {
            out[s] -= group[2];
            out[d] += group[2];
        }
    }
    out
}

pub fn richest(balances: &[i64]) -> i64 {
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

    #[test]
    fn spec_examples() {
        assert_eq!(transfer(&[5, 0], 0, 1, 3), vec![2, 3]);
        assert_eq!(apply_batch(&[5, 0], &[0, 1, 3, 0, 1, 9, 1, 0]), vec![2, 3]);
        assert_eq!(richest(&[3, 7, 7]), 1);
    }

    #[test]
    fn input_not_modified() {
        let b = vec![5, 0];
        let _ = transfer(&b, 0, 1, 5);
        let _ = apply_batch(&b, &[0, 1, 5]);
        assert_eq!(b, vec![5, 0]);
    }

    #[test]
    fn transfer_panics() {
        use std::panic::catch_unwind;
        let bad: Vec<(Vec<i64>, i64, i64, i64)> = vec![
            (vec![5, 0], 0, 0, 1),
            (vec![5, 0], 0, 2, 1),
            (vec![5, 0], -1, 1, 1),
            (vec![5, 0], 0, 1, 0),
            (vec![5, 0], 0, 1, -3),
            (vec![5, 0], 0, 1, 6),
            (vec![5, -1, 0], 0, 2, 1),
            (vec![5, i64::MAX], 0, 1, 1),
            (vec![5, 0], i64::MIN, 1, 1),
        ];
        for (b, s, d, a) in bad {
            assert!(catch_unwind(move || transfer(&b, s, d, a)).is_err());
        }
    }

    #[test]
    fn batch_never_fails() {
        let ops = [i64::MIN, i64::MAX, 1, 0, 1, i64::MIN, 0, 1, i64::MAX, 1, 0, 0, 0, 1, 1, 7];
        assert_eq!(apply_batch(&[5, i64::MAX - 1], &ops), vec![4, i64::MAX]);
        assert_eq!(apply_batch(&[5, -1], &[0, 1, 1]), vec![5, -1]);
        assert_eq!(apply_batch(&[], &[0, 1, 1]), Vec::<i64>::new());
        let big: Vec<i64> = (0..3_000_000).map(|i| [0, 1, 1, 1, 0, 1][i % 6]).collect();
        assert_eq!(apply_batch(&[1, 0], &big), vec![1, 0]);
    }

    #[test]
    fn richest_cases() {
        assert_eq!(richest(&[0]), 0);
        assert_eq!(richest(&[1, 9, 2, 9]), 1);
        assert_eq!(richest(&[i64::MIN, -5]), 1);
    }
}
