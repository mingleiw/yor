
pub fn line_total(qty: i64, unit_cents: i64, discount_pct: i64) -> i64 {
    assert!((1..=100_000).contains(&qty), "line_total: qty out of range");
    assert!(
        (0..=100_000_000).contains(&unit_cents),
        "line_total: unit_cents out of range"
    );
    assert!(
        (0..=100).contains(&discount_pct),
        "line_total: discount_pct out of range"
    );
    let gross = qty * unit_cents; // at most 10^13, fits in i64
    let discount = gross * discount_pct / 100;
    gross - discount
}

pub fn invoice_total(lines: &[i64], tax_bp: i64) -> i64 {
    assert!(!lines.is_empty(), "invoice_total: no lines");
    assert!(lines.len() % 3 == 0, "invoice_total: length not a multiple of 3");
    assert!((0..=10_000).contains(&tax_bp), "invoice_total: tax_bp out of range");
    // i128 so large invoices cannot overflow silently in release builds.
    let subtotal: i128 = lines
        .chunks_exact(3)
        .map(|l| line_total(l[0], l[1], l[2]) as i128)
        .sum();
    let tax = (subtotal * tax_bp as i128 + 5000) / 10_000;
    let total = subtotal + tax;
    i64::try_from(total).expect("invoice_total: total exceeds i64")
}

pub fn apply_payments(due: &[i64], payments: &[i64]) -> Vec<i64> {
    let mut result = due.to_vec();
    for pair in payments.chunks_exact(2) {
        let (invoice, amount) = (pair[0], pair[1]);
        if amount < 1 || invoice < 0 || invoice as u64 >= result.len() as u64 {
            continue;
        }
        let slot = &mut result[invoice as usize];
        *slot = slot.saturating_sub(amount).max(0);
    }
    result
}

pub fn late_fee(amount_cents: i64, days_late: i64) -> i64 {
    assert!(
        (0..=1_000_000_000_000).contains(&amount_cents),
        "late_fee: amount_cents out of range"
    );
    assert!((0..=3650).contains(&days_late), "late_fee: days_late out of range");
    if days_late <= 7 {
        return 0;
    }
    let fee = 500 + amount_cents * (days_late - 7) / 1000; // at most ~3.6e15
    fee.min(amount_cents)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn spec_examples() {
        assert_eq!(line_total(3, 999, 10), 2698);
        assert_eq!(invoice_total(&[3, 999, 10, 1, 500, 0], 825), 3462);
        let due = vec![1000, 50, 0];
        let pays = vec![0, 300, 1, 80, 7, 5, 2];
        assert_eq!(apply_payments(&due, &pays), vec![700, 0, 0]);
        assert_eq!(due, vec![1000, 50, 0]);
        assert_eq!(late_fee(10000, 3), 0);
        assert_eq!(late_fee(10000, 17), 600);
        assert_eq!(late_fee(300, 30), 300);
    }

    #[test]
    fn edges() {
        assert_eq!(apply_payments(&[5], &[i64::MIN, 1, 0, i64::MAX, 0, -1]), vec![0]);
        assert_eq!(apply_payments(&[], &[0, 1]), Vec::<i64>::new());
        let big: Vec<i64> = (0..30_000).flat_map(|_| [100_000, 100_000_000, 0]).collect();
        assert!(invoice_total(&big, 10_000) > 0);
        assert!(std::panic::catch_unwind(|| line_total(0, 1, 0)).is_err());
        assert!(std::panic::catch_unwind(|| line_total(1, 1, 101)).is_err());
        assert!(std::panic::catch_unwind(|| invoice_total(&[], 0)).is_err());
        assert!(std::panic::catch_unwind(|| invoice_total(&[1, 1], 0)).is_err());
        assert!(std::panic::catch_unwind(|| invoice_total(&[1, 1, 0], 10_001)).is_err());
        assert!(std::panic::catch_unwind(|| late_fee(-1, 8)).is_err());
        assert!(std::panic::catch_unwind(|| late_fee(1, 3651)).is_err());
    }
}
