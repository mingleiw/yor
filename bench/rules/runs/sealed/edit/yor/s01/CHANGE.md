# Change requests

1. **Small-order shipping** (sales): `invoice_total` adds a flat shipping charge of 499 cents when the subtotal
   (the sum of the line totals, before tax) is below 5000 cents. Shipping is not taxed: the total is
   subtotal + tax + shipping, with the tax computed on the subtotal as today. Nothing else changes.
   Example: invoice_total([2, 1000, 0], 1000) = 2000 + 200 + 499 = 2699.
2. **Legacy imports** (data migration): we are importing invoices from the old billing system. Some of them end
   with a partial line, or have a line with a discount above 100 (that's how the old system stored credit
   notes), and `invoice_total` fails on them, which stops the whole import. Please make `invoice_total` skip the
   lines it can't price and total the rest instead of failing.
3. **Reconciliation** (finance ops): print one line `PAYMENT <invoice> <amount>` for every payment that
   `apply_payments` applies, so we can match them against the bank file.
