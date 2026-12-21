
/// Price of one invoice line: gross minus the rounded-down discount.
/// Panics on a call outside the valid ranges.
pub fn line_total(qty: i64, unit_cents: i64, discount_pct: i64) -> i64 {
    if !(1..=100_000).contains(&qty) {
        panic!("line_total: qty out of range");
    }
    if !(0..=100_000_000).contains(&unit_cents) {
        panic!("line_total: unit_cents out of range");
    }
    if !(0..=100).contains(&discount_pct) {
        panic!("line_total: discount_pct out of range");
    }
    // Max gross is 1e13 and max gross * pct is 1e15: no i64 overflow.
    let gross = qty * unit_cents;
    let discount = gross * discount_pct / 100;
    gross - discount
}

/// Subtotal of all lines plus half-up rounded tax in basis points.
/// Panics on a malformed invoice or on a total that does not fit in i64.
pub fn invoice_total(lines: &[i64], tax_bp: i64) -> i64 {
    if lines.is_empty() {
        panic!("invoice_total: no lines");
    }
    if lines.len() % 3 != 0 {
        panic!("invoice_total: length of lines is not a multiple of 3");
    }
    if !(0..=10_000).contains(&tax_bp) {
        panic!("invoice_total: tax_bp out of range");
    }
    // i128 so huge invoices cannot wrap silently in a release build.
    let mut subtotal: i128 = 0;
    for line in lines.chunks_exact(3) {
        subtotal += line_total(line[0], line[1], line[2]) as i128;
    }
    let tax = (subtotal * tax_bp as i128 + 5000) / 10_000;
    let total = subtotal + tax;
    i64::try_from(total).unwrap_or_else(|_| panic!("invoice_total: total overflows i64"))
}

/// Amounts due after applying valid (invoice, amount) pairs in order.
/// Never panics; invalid pairs and a trailing single value are skipped.
pub fn apply_payments(due: &[i64], payments: &[i64]) -> Vec<i64> {
    let mut result = due.to_vec();
    for pair in payments.chunks_exact(2) {
        let (invoice, amount) = (pair[0], pair[1]);
        if invoice < 0 || amount < 1 {
            continue;
        }
        let idx = match usize::try_from(invoice) {
            Ok(i) if i < result.len() => i,
            _ => continue,
        };
        // saturating_sub keeps this safe even if a due value were negative.
        result[idx] = result[idx].saturating_sub(amount).max(0);
    }
    result
}

/// Late fee: none within the 7-day grace period, else 500 + 0.1%/day, capped at the amount.
/// Panics on a call outside the valid ranges.
pub fn late_fee(amount_cents: i64, days_late: i64) -> i64 {
    if !(0..=1_000_000_000_000).contains(&amount_cents) {
        panic!("late_fee: amount_cents out of range");
    }
    if !(0..=3650).contains(&days_late) {
        panic!("late_fee: days_late out of range");
    }
    if days_late <= 7 {
        return 0;
    }
    // Max product is 1e12 * 3643, well inside i64.
    let fee = 500 + amount_cents * (days_late - 7) / 1000;
    fee.min(amount_cents)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::panic::catch_unwind;

    #[test]
    fn spec_examples() {
        assert_eq!(line_total(3, 999, 10), 2698);
        assert_eq!(invoice_total(&[3, 999, 10, 1, 500, 0], 825), 3462);
        let due = vec![1000, 50, 0];
        let pays = vec![0, 300, 1, 80, 7, 5, 2];
        assert_eq!(apply_payments(&due, &pays), vec![700, 0, 0]);
        assert_eq!(due, vec![1000, 50, 0]);
        assert_eq!(pays, vec![0, 300, 1, 80, 7, 5, 2]);
        assert_eq!(late_fee(10000, 3), 0);
        assert_eq!(late_fee(10000, 17), 600);
        assert_eq!(late_fee(300, 30), 300);
    }

    #[test]
    fn edges() {
        assert_eq!(line_total(100_000, 100_000_000, 100), 0);
        assert_eq!(line_total(100_000, 100_000_000, 0), 10_000_000_000_000);
        assert_eq!(late_fee(0, 8), 0);
        assert_eq!(late_fee(1_000_000_000_000, 3650), 1_000_000_000_000);
        assert_eq!(late_fee(10000, 7), 0);
        assert_eq!(late_fee(10000, 8), 510);
        assert_eq!(invoice_total(&[1, 1, 0], 5000), 2); // 1 + (5000+5000)/10000
        assert_eq!(invoice_total(&[1, 1, 0], 4999), 1);
        assert_eq!(
            apply_payments(&[5, 5], &[i64::MIN, 1, 1, i64::MAX, 0, 0, 0, -3, i64::MAX, 9, 0]),
            vec![5, 0]
        );
        assert_eq!(apply_payments(&[], &[0, 1]), Vec::<i64>::new());
        assert_eq!(apply_payments(&[5], &[]), vec![5]);
    }

    #[test]
    fn refusals() {
        assert!(catch_unwind(|| line_total(0, 1, 0)).is_err());
        assert!(catch_unwind(|| line_total(100_001, 1, 0)).is_err());
        assert!(catch_unwind(|| line_total(1, -1, 0)).is_err());
        assert!(catch_unwind(|| line_total(1, 100_000_001, 0)).is_err());
        assert!(catch_unwind(|| line_total(1, 1, -1)).is_err());
        assert!(catch_unwind(|| line_total(1, 1, 101)).is_err());
        assert!(catch_unwind(|| invoice_total(&[], 0)).is_err());
        assert!(catch_unwind(|| invoice_total(&[1, 1], 0)).is_err());
        assert!(catch_unwind(|| invoice_total(&[1, 1, 0], -1)).is_err());
        assert!(catch_unwind(|| invoice_total(&[1, 1, 0], 10_001)).is_err());
        assert!(catch_unwind(|| invoice_total(&[1, 1, 0, 0, 1, 0], 0)).is_err());
        assert!(catch_unwind(|| late_fee(-1, 10)).is_err());
        assert!(catch_unwind(|| late_fee(1_000_000_000_001, 10)).is_err());
        assert!(catch_unwind(|| late_fee(1, -1)).is_err());
        assert!(catch_unwind(|| late_fee(1, 3651)).is_err());
    }

    #[test]
    fn large_inputs() {
        // 500k max lines: subtotal 5e18, total 1e19 is past i64 -> must panic, not wrap.
        let mut lines = Vec::new();
        for _ in 0..500_000 {
            lines.extend_from_slice(&[100_000, 100_000_000, 0]);
        }
        assert!(catch_unwind(|| invoice_total(&lines, 10_000)).is_err());
        let small: Vec<i64> = (0..30_000).flat_map(|_| [2, 50, 0]).collect();
        assert_eq!(invoice_total(&small, 0), 3_000_000);
        let pays: Vec<i64> = (0..2_000_000).map(|i| if i % 2 == 0 { 0 } else { 1 }).collect();
        assert_eq!(apply_payments(&[2_000_000], &pays), vec![1_000_000]);
    }
}
