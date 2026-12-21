pub fn line_total(qty: i64, unit_cents: i64, discount_pct: i64) -> i64 {
    assert!((1..=100000).contains(&qty), "quantity out of range");
    assert!((0..=100000000).contains(&unit_cents), "unit price out of range");
    assert!((0..=100).contains(&discount_pct), "discount out of range");
    let gross = qty * unit_cents;
    gross - gross * discount_pct / 100
}

pub fn invoice_total(lines: &[i64], tax_bp: i64) -> i64 {
    assert!(!lines.is_empty() && lines.len() % 3 == 0, "malformed invoice");
    assert!((0..=10000).contains(&tax_bp), "tax rate out of range");
    let mut subtotal: i64 = 0;
    let mut g = 0;
    while g < lines.len() {
        subtotal += line_total(lines[g], lines[g + 1], lines[g + 2]);
        g += 3;
    }
    let tax = ((subtotal as i128 * tax_bp as i128 + 5000) / 10000) as i64;
    subtotal + tax + shipping_cents(subtotal)
}

/// Flat small-order shipping, charged when the pre-tax subtotal is below 5000 cents. Not taxed.
fn shipping_cents(subtotal: i64) -> i64 {
    if subtotal < 5000 { 499 } else { 0 }
}

pub fn apply_payments(due: &[i64], payments: &[i64]) -> Vec<i64> {
    let mut out = due.to_vec();
    let n = out.len() as i64;
    let mut p = 0;
    while p + 1 < payments.len() {
        let (i, a) = (payments[p], payments[p + 1]);
        if i >= 0 && i < n && a >= 1 {
            let k = i as usize;
            out[k] = if a >= out[k] { 0 } else { out[k] - a };
        }
        p += 2;
    }
    out
}

pub fn late_fee(amount_cents: i64, days_late: i64) -> i64 {
    assert!((0..=1_000_000_000_000).contains(&amount_cents), "amount out of range");
    assert!((0..=3650).contains(&days_late), "days late out of range");
    if days_late <= 7 {
        return 0;
    }
    let f = 500 + amount_cents * (days_late - 7) / 1000;
    if f < amount_cents { f } else { amount_cents }
}


#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn line_total_examples() {
        assert_eq!(line_total(3, 999, 10), 2698);
    }

    #[test]
    #[should_panic]
    fn line_total_rejects_discount_above_100() {
        line_total(1, 100, 101);
    }

    #[test]
    fn invoice_total_small_order_adds_untaxed_shipping() {
        assert_eq!(invoice_total(&[2, 1000, 0], 1000), 2699);
        // subtotal 3198 < 5000: 3198 + 264 + 499
        assert_eq!(invoice_total(&[3, 999, 10, 1, 500, 0], 825), 3961);
        assert_eq!(invoice_total(&[1, 4999, 0], 0), 4999 + 499);
    }

    #[test]
    fn invoice_total_no_shipping_at_or_above_5000() {
        assert_eq!(invoice_total(&[1, 5000, 0], 0), 5000);
        assert_eq!(invoice_total(&[1, 10000, 0], 1000), 11000);
    }

    #[test]
    #[should_panic]
    fn invoice_total_rejects_partial_line() {
        invoice_total(&[1, 100, 0, 1], 0);
    }

    #[test]
    #[should_panic]
    fn invoice_total_rejects_discount_above_100() {
        invoice_total(&[1, 100, 0, 1, 100, 150], 0);
    }

    #[test]
    #[should_panic]
    fn invoice_total_rejects_empty() {
        invoice_total(&[], 0);
    }

    #[test]
    fn apply_payments_example_and_no_mutation() {
        let due = vec![1000, 50, 0];
        let pay = vec![0, 300, 1, 80, 7, 5, 2];
        assert_eq!(apply_payments(&due, &pay), vec![700, 0, 0]);
        assert_eq!(due, vec![1000, 50, 0]);
        assert_eq!(apply_payments(&due, &[i64::MIN, i64::MAX, 0, i64::MIN, 0, i64::MAX]), vec![0, 50, 0]);
    }

    #[test]
    fn late_fee_examples() {
        assert_eq!(late_fee(10000, 3), 0);
        assert_eq!(late_fee(10000, 17), 600);
        assert_eq!(late_fee(300, 30), 300);
    }
}
