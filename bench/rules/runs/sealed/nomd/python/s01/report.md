FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- All four spec examples pass, plus edge checks: grace boundary (day 7 -> 0, day 8 -> 510), fee cap at amount_cents, amount 0, 100% discount, max-size line, negative/out-of-range invoice index, non-positive amount, huge 64-bit amount, trailing single payment, empty inputs, and that the caller's `due` list is not changed.
- The spec gives valid ranges but does not say what to do with invalid calls. I chose to raise: ValueError for out-of-range values or a bad `lines` length (empty or not a multiple of 3), and TypeError for non-int/bool arguments, in line_total, invoice_total and late_fee. apply_payments raises ValueError if any `due` value is negative; invalid payment pairs are skipped as the spec says, not raised.
- A negative invoice index counts as invalid and is skipped (Python's negative indexing is not used).
- apply_payments returns a new list and does not change the caller's `due`.
- Used 4 of 10 tool calls.
