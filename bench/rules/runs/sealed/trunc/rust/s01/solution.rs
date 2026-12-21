// Invoice arithmetic. All amounts are integer cents.
// Wide intermediates (i128) are used so that no result silently wraps in a release build.

const MAX_QTY: i64 = 100_000;
const MAX_UNIT_CENTS: i64 = 100_000_000;
const MAX_TAX_BP: i64 = 10_000;
const GRACE_DAYS: i64 = 7;

pub fn line_total(qty: i64, unit_cents: i64, discount_pct: i64) -> i64 {
    if !(1..=MAX_QTY).contains(&qty) {
        panic!("line_total: qty {} outside 1..={}", qty, MAX_QTY);
    }
    if !(0..=MAX_UNIT_CENTS).contains(&unit_cents) {
        panic!("line_total: unit_cents {} outside 0..={}", unit_cents, MAX_UNIT_CENTS);
    }
    if !(0..=100).contains(&discount_pct) {
        panic!("line_total: discount_pct {} outside 0..=100", discount_pct);
    }
    // In range, gross <= 1e13 and gross * 100 <= 1e15, so i64 cannot overflow here.
    let gross = qty * unit_cents;
    let discount = gross * discount_pct / 100;
    gross - discount
}

pub fn invoice_total(lines: &[i64], tax_bp: i64) -> i64 {
    if lines.is_empty() {
        panic!("invoice_total: invoice has no lines");
    }
    if lines.len() % 3 != 0 {
        panic!("invoice_total: lines length {} is not a multiple of 3", lines.len());
    }
    if !(0..=MAX_TAX_BP).contains(&tax_bp) {
        panic!("invoice_total: tax_bp {} outside 0..={}", tax_bp, MAX_TAX_BP);
    }
    // Validate and price every line before computing anything else; line_total panics on a bad line.
    let subtotal: i128 = lines
        .chunks_exact(3)
        .map(|l| line_total(l[0], l[1], l[2]) as i128)
        .sum();
    let tax = (subtotal * tax_bp as i128 + 5000) / 10000;
    let total = subtotal + tax;
    // A total that does not fit in i64 must not be returned wrapped.
    i64::try_from(total).unwrap_or_else(|_| panic!("invoice_total: total {} overflows i64", total))
}

pub fn apply_payments(due: &[i64], payments: &[i64]) -> Vec<i64> {
    let mut result = due.to_vec();
    // chunks_exact drops a trailing single number.
    for pair in payments.chunks_exact(2) {
        let (invoice, amount) = (pair[0], pair[1]);
        if amount < 1 {
            continue;
        }
        let idx = match usize::try_from(invoice) {
            Ok(i) if i < result.len() => i,
            _ => continue,
        };
        // Clamp at 0; comparing first avoids any subtraction overflow.
        result[idx] = if amount >= result[idx] { 0 } else { result[idx] - amount };
    }
    result
}

pub fn late_fee(amount_cents: i64, days_late: i64) -> i64 {
    if days_late <= GRACE_DAYS {
        return 0;
    }
    let fee = 500 + (amount_cents as i128) * ((days_late - GRACE_DAYS) as i128) / 1000;
    // fee is capped by amount_cents, so the result always fits in i64.
    fee.min(amount_cents as i128) as i64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn line_total_examples() {
        assert_eq!(line_total(3, 999, 10), 2698);
        assert_eq!(line_total(1, 0, 0), 0);
        assert_eq!(line_total(100_000, 100_000_000, 0), 10_000_000_000_000);
        assert_eq!(line_total(100_000, 100_000_000, 100), 0);
        assert_eq!(line_total(1, 99, 50), 50); // discount 49.5 rounds down to 49
    }

    #[test]
    #[should_panic]
    fn line_total_rejects_zero_qty() {
        line_total(0, 1, 0);
    }
    #[test]
    #[should_panic]
    fn line_total_rejects_big_qty() {
        line_total(100_001, 1, 0);
    }
    #[test]
    #[should_panic]
    fn line_total_rejects_negative_unit() {
        line_total(1, -1, 0);
    }
    #[test]
    #[should_panic]
    fn line_total_rejects_big_unit() {
        line_total(1, 100_000_001, 0);
    }
    #[test]
    #[should_panic]
    fn line_total_rejects_bad_discount() {
        line_total(1, 1, 101);
    }
    #[test]
    #[should_panic]
    fn line_total_rejects_negative_discount() {
        line_total(1, 1, -1);
    }

    #[test]
    fn invoice_total_examples() {
        let lines = [3, 999, 10, 1, 500, 0];
        assert_eq!(invoice_total(&lines, 825), 3462);
        assert_eq!(lines, [3, 999, 10, 1, 500, 0]);
        assert_eq!(invoice_total(&[1, 100, 0], 0), 100);
        assert_eq!(invoice_total(&[1, 100, 0], 10_000), 200);
        assert_eq!(invoice_total(&[1, 1, 0], 5000), 2); // 0.5 rounds half up
    }

    #[test]
    fn invoice_total_large_no_wrap() {
        // 1000 max lines: subtotal 1e16, times 1e4 would overflow i64 in the intermediate.
        let mut lines = Vec::new();
        for _ in 0..1000 {
            lines.extend_from_slice(&[100_000, 100_000_000, 0]);
        }
        assert_eq!(invoice_total(&lines, 10_000), 20_000_000_000_000_000);
    }

    #[test]
    #[should_panic]
    fn invoice_total_rejects_empty() {
        invoice_total(&[], 0);
    }
    #[test]
    #[should_panic]
    fn invoice_total_rejects_bad_length() {
        invoice_total(&[1, 1, 0, 1], 0);
    }
    #[test]
    #[should_panic]
    fn invoice_total_rejects_bad_line() {
        invoice_total(&[1, 1, 0, 0, 1, 0], 0);
    }
    #[test]
    #[should_panic]
    fn invoice_total_rejects_bad_tax() {
        invoice_total(&[1, 1, 0], 10_001);
    }
    #[test]
    #[should_panic]
    fn invoice_total_rejects_negative_tax() {
        invoice_total(&[1, 1, 0], -1);
    }

    #[test]
    fn apply_payments_examples() {
        let due = [1000, 50, 0];
        let payments = [0, 300, 1, 80, 7, 5, 2];
        assert_eq!(apply_payments(&due, &payments), vec![700, 0, 0]);
        assert_eq!(due, [1000, 50, 0]);
        assert_eq!(payments, [0, 300, 1, 80, 7, 5, 2]);
    }

    #[test]
    fn apply_payments_never_fails() {
        let due = [100, 200];
        let p = [
            -1, 50, i64::MIN, 50, i64::MAX, 50, 0, 0, 0, -5, 0, i64::MIN, 1, i64::MAX, 0, 30,
        ];
        assert_eq!(apply_payments(&due, &p), vec![70, 0]);
        assert_eq!(apply_payments(&[], &p), Vec::<i64>::new());
        assert_eq!(apply_payments(&due, &[]), vec![100, 200]);
        assert_eq!(apply_payments(&due, &[0]), vec![100, 200]);
    }

    #[test]
    fn late_fee_examples() {
        assert_eq!(late_fee(10000, 3), 0);
        assert_eq!(late_fee(10000, 7), 0);
        assert_eq!(late_fee(10000, 8), 510);
        assert_eq!(late_fee(10000, 17), 600);
        assert_eq!(late_fee(300, 30), 300);
        assert_eq!(late_fee(0, 100), 0);
        assert_eq!(late_fee(1_000_000_000_000, 3650), 1_000_000_000_000);
        assert_eq!(late_fee(1_000_000_000_000, 8), 1_000_000_500);
    }
}
