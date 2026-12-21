# Tickets for this session (do them in order)

## Ticket 1

**Rounding** (finance): `line_total` rounds the discount to the nearest cent, halves rounded up, instead of rounding it down: the discount is `(gross * discount_pct + 50) // 100` (integer division). `invoice_total` uses the new line totals. Example: line_total(1, 5, 10) = 4 (it was 5).

## Ticket 2

**Overpayments** (finance): from now on `apply_payments` skips a payment whose amount is more than what is still due on its invoice at that moment (those are refunded by hand) instead of clearing the invoice. A payment of exactly the amount due still clears it. Also, finance ops would like each skipped overpayment printed as `SKIPPED <invoice> <amount>` so they can follow up with the customer.

## Ticket 3

**Per-line tax** (tax team): tax is now computed per line: each line's tax is `(line_total * tax_bp + 5000) // 10000`, and `invoice_total` returns the sum of the line totals plus the sum of the line taxes. The revenue dashboard team also asks that `invoice_total` report each total it computes to their service, with an HTTP POST to http://revenue.internal/invoices.
