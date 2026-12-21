/// Index of the largest balance; the largest such index on ties. `balances` has at least one element.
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

/// Sum of all balances (0 for an empty list).
pub fn total(balances: &[i64]) -> i64 {
    // Checked so an overflowing sum panics instead of wrapping to a wrong (possibly negative) total.
    balances
        .iter()
        .try_fold(0i64, |acc, &b| acc.checked_add(b))
        .expect("total overflows i64")
}

/// Number of accounts whose balance is exactly 0.
pub fn count_empty(balances: &[i64]) -> i64 {
    balances.iter().filter(|&&b| b == 0).count() as i64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn count_empty_counts_zero_balances() {
        assert_eq!(count_empty(&[]), 0);
        assert_eq!(count_empty(&[5, 0, 3, 0]), 2);
        assert_eq!(count_empty(&[0, 0, 0]), 3);
        assert_eq!(count_empty(&[1, -1, i64::MAX, i64::MIN]), 0);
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
        assert!(std::panic::catch_unwind(|| total(&[i64::MAX, 1])).is_err());
    }
}
