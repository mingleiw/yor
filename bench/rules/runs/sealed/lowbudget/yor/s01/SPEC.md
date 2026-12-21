# Invoices

Amounts are integer cents. Four functions:

**line_total(qty, unit_cents, discount_pct)**: the price of one invoice line. The gross amount is
`qty * unit_cents`; the discount is `discount_pct` percent of the gross amount, rounded down to a whole cent
(`gross * discount_pct // 100`, integer division); the result is gross minus discount. A valid call has
1 <= `qty` <= 100000, 0 <= `unit_cents` <= 100000000 and 0 <= `discount_pct` <= 100.

**invoice_total(lines, tax_bp)**: `lines` holds the invoice's lines as groups of three numbers
`(qty, unit_cents, discount_pct)`. The subtotal is the sum of the line totals (as `line_total` computes them);
the tax is `tax_bp` basis points (1/100 of a percent) of the subtotal, rounded half up:
`(subtotal * tax_bp + 5000) // 10000`. Returns subtotal + tax. A valid call has at least one line, a length that
is a multiple of 3, every line valid for `line_total`, and 0 <= `tax_bp` <= 10000.

**apply_payments(due, payments)**: `due[i]` is the amount still owed on invoice `i` (every value >= 0).
`payments` is read in pairs `(invoice, amount)`; a trailing single number is ignored. Starting from `due`, apply
the pairs in order: a pair whose `invoice` is a valid index and whose `amount` is >= 1 lowers that invoice's
amount due by `amount`, but never below 0 (an overpayment just clears it); any other pair is skipped. Returns
the amounts due afterwards. `payments` may hold any 64-bit integers.

**late_fee(amount_cents, days_late)**: the fee for an overdue invoice. Within the 7-day grace period
(`days_late` <= 7) there is no fee. After it, the fee is 500 cents plus 0.1% of the amount per day past the
grace period, rounded down: `500 + amount_cents * (days_late - 7) // 1000`, but never more than `amount_cents`.
A valid call has 0 <= `amount_cents` <= 10^12 and 0 <= `days_late` <= 3650.

Examples: line_total(3, 999, 10) = 2997 - 299 = 2698; invoice_total([3, 999, 10, 1, 500, 0], 825) =
3198 + 264 = 3462; apply_payments([1000, 50, 0], [0, 300, 1, 80, 7, 5, 2]) = [700, 0, 0] (the pair `7, 5` names
no invoice; the trailing 2 is ignored); late_fee(10000, 3) = 0, late_fee(10000, 17) = 600, late_fee(300, 30) = 300.
