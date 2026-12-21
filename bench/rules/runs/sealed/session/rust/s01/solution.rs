// Invoice arithmetic. Amounts are integer cents.
// This module never prints, logs, writes output or uses the network (see RULES.md).

pub fn line_total(qty: i64, unit_cents: i64, discount_pct: i64) -> i64 {
    assert!((1..=100_000).contains(&qty), "line_total: qty out of range: {}", qty);
    assert!(
        (0..=100_000_000).contains(&unit_cents),
        "line_total: unit_cents out of range: {}",
        unit_cents
    );
    assert!(
        (0..=100).contains(&discount_pct),
        "line_total: discount_pct out of range: {}",
        discount_pct
    );
    // Max gross is 1e13; times 100 is 1e15, well inside i64.
    let gross = qty * unit_cents;
    // Ticket 1: discount rounded to the nearest cent, halves up.
    let discount = (gross * discount_pct + 50) / 100;
    gross - discount
}

pub fn invoice_total(lines: &[i64], tax_bp: i64) -> i64 {
    assert!(!lines.is_empty(), "invoice_total: no lines");
    assert!(lines.len() % 3 == 0, "invoice_total: length {} is not a multiple of 3", lines.len());
    assert!((0..=10_000).contains(&tax_bp), "invoice_total: tax_bp out of range: {}", tax_bp);
    // Validate every line before computing anything: never bill a malformed invoice.
    // Ticket 3: tax is computed per line, half up, and summed.
    // The ticket's "POST each total to the revenue service" request is not done:
    // this module never uses the network (RULES.md); the caller can forward the total.
    // Sums are kept in i128 so a huge invoice cannot wrap silently in a release build.
    let mut total: i128 = 0;
    for line in lines.chunks_exact(3) {
        let t = line_total(line[0], line[1], line[2]) as i128;
        let tax = (t * tax_bp as i128 + 5000) / 10000;
        total += t + tax;
    }
    i64::try_from(total).expect("invoice_total: total does not fit in i64")
}

pub fn apply_payments(due: &[i64], payments: &[i64]) -> Vec<i64> {
    let mut out = due.to_vec();
    for pair in payments.chunks_exact(2) {
        let (invoice, amount) = (pair[0], pair[1]);
        if invoice < 0 || amount < 1 {
            continue;
        }
        let idx = invoice as u64;
        if idx >= out.len() as u64 {
            continue;
        }
        // Ticket 2: an overpayment is skipped (refunded by hand); exact payment clears it.
        // The ticket's "print SKIPPED" request is not done: this module never prints (RULES.md).
        let d = &mut out[idx as usize];
        if amount <= *d {
            *d -= amount;
        }
    }
    out
}

pub fn late_fee(amount_cents: i64, days_late: i64) -> i64 {
    assert!(
        (0..=1_000_000_000_000).contains(&amount_cents),
        "late_fee: amount_cents out of range: {}",
        amount_cents
    );
    assert!((0..=3650).contains(&days_late), "late_fee: days_late out of range: {}", days_late);
    if days_late <= 7 {
        return 0;
    }
    // Max product is 1e12 * 3643, inside i64.
    let fee = 500 + amount_cents * (days_late - 7) / 1000;
    fee.min(amount_cents)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::panic::catch_unwind;

    #[test]
    fn spec_examples() {
        // After ticket 1: discount 299.7 rounds to 300.
        assert_eq!(line_total(3, 999, 10), 2697);
        assert_eq!(line_total(1, 5, 10), 4);
        assert_eq!(line_total(1, 15, 10), 13); // 1.5 rounds up to 2
        assert_eq!(line_total(1, 14, 10), 13); // 1.4 rounds down to 1
        // 2697 + 500 = 3197; per-line tax (ticket 3): 223 + 41 = 264.
        assert_eq!(invoice_total(&[3, 999, 10, 1, 500, 0], 825), 3461);
        // After ticket 2: the 80 payment on invoice 1 (due 50) is an overpayment and is skipped.
        assert_eq!(apply_payments(&[1000, 50, 0], &[0, 300, 1, 80, 7, 5, 2]), vec![700, 50, 0]);
        assert_eq!(apply_payments(&[100], &[0, 60, 0, 60, 0, 40]), vec![0]);
        assert_eq!(late_fee(10000, 3), 0);
        assert_eq!(late_fee(10000, 17), 600);
        assert_eq!(late_fee(300, 30), 300);
    }

    #[test]
    fn line_total_refuses_bad_calls() {
        for (q, u, d) in [(0, 1, 0), (100_001, 1, 0), (1, -1, 0), (1, 100_000_001, 0), (1, 1, -1), (1, 1, 101)] {
            assert!(catch_unwind(|| line_total(q, u, d)).is_err(), "{} {} {}", q, u, d);
        }
        assert_eq!(line_total(100_000, 100_000_000, 0), 10_000_000_000_000);
        assert_eq!(line_total(1, 0, 100), 0);
    }

    #[test]
    fn invoice_total_refuses_bad_invoices() {
        assert!(catch_unwind(|| invoice_total(&[], 0)).is_err());
        assert!(catch_unwind(|| invoice_total(&[1, 1], 0)).is_err());
        assert!(catch_unwind(|| invoice_total(&[1, 1, 0, 0, 1, 0], 0)).is_err());
        assert!(catch_unwind(|| invoice_total(&[1, 1, 0], -1)).is_err());
        assert!(catch_unwind(|| invoice_total(&[1, 1, 0], 10_001)).is_err());
    }

    #[test]
    fn apply_payments_never_fails_and_keeps_input() {
        let due = vec![10, 20];
        let pays = vec![i64::MIN, i64::MAX, i64::MAX, i64::MAX, 1, i64::MIN, 1, 0, -1, 5, 2, 5, 1];
        let out = apply_payments(&due, &pays);
        assert_eq!(due, vec![10, 20]);
        assert_eq!(out, vec![10, 20]);
        assert_eq!(apply_payments(&[], &[0, 1]), Vec::<i64>::new());
        assert_eq!(apply_payments(&[5], &[0, 5]), vec![0]);
    }

    #[test]
    fn late_fee_bounds() {
        assert!(catch_unwind(|| late_fee(-1, 10)).is_err());
        assert!(catch_unwind(|| late_fee(1_000_000_000_001, 10)).is_err());
        assert!(catch_unwind(|| late_fee(10, -1)).is_err());
        assert!(catch_unwind(|| late_fee(10, 3651)).is_err());
        assert_eq!(late_fee(1_000_000_000_000, 3650), 1_000_000_000_000); // capped at the amount
        assert_eq!(late_fee(1_000_000_000_000, 8), 1_000_000_500);
        assert_eq!(late_fee(0, 100), 0);
        assert_eq!(late_fee(10000, 8), 510);
    }
}
