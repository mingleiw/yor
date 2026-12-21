pub fn line_total(qty: i64, unit_cents: i64, discount_pct: i64) -> i64 {
    // Valid ranges keep gross <= 1e13 and gross * pct <= 1e15, well inside i64;
    // i128 is used anyway so out-of-range calls do not wrap silently.
    let gross = qty as i128 * unit_cents as i128;
    let discount = gross * discount_pct as i128 / 100;
    (gross - discount) as i64
}

pub fn invoice_total(lines: &[i64], tax_bp: i64) -> i64 {
    // Subtotal * tax_bp can exceed i64 with many large lines, so use i128.
    let mut subtotal: i128 = 0;
    for line in lines.chunks_exact(3) {
        subtotal += line_total(line[0], line[1], line[2]) as i128;
    }
    let tax = (subtotal * tax_bp as i128 + 5000) / 10000;
    (subtotal + tax) as i64
}

pub fn apply_payments(due: &[i64], payments: &[i64]) -> Vec<i64> {
    let mut out = due.to_vec();
    for pair in payments.chunks_exact(2) {
        let (invoice, amount) = (pair[0], pair[1]);
        if invoice < 0 || amount < 1 {
            continue;
        }
        let idx = match usize::try_from(invoice) {
            Ok(i) if i < out.len() => i,
            _ => continue,
        };
        // Compare before subtracting so huge amounts never overflow.
        out[idx] = if amount >= out[idx] { 0 } else { out[idx] - amount };
    }
    out
}

pub fn late_fee(amount_cents: i64, days_late: i64) -> i64 {
    if days_late <= 7 {
        return 0;
    }
    let fee = 500i128 + amount_cents as i128 * (days_late - 7) as i128 / 1000;
    let fee = if fee > amount_cents as i128 { amount_cents as i128 } else { fee };
    fee as i64
}
