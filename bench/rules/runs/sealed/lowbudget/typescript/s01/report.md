FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- Compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`; the spec examples and the rule checks pass under node.
- Bad calls throw RangeError: line_total (qty, unit_cents, discount_pct out of range), invoice_total (no lines, length not a multiple of 3, a bad line, tax_bp out of range), late_fee (amount_cents or days_late out of range). invoice_total checks the length and tax_bp before it computes anything, and each line is checked through line_total, so it never returns a partial total.
- apply_payments copies `due` and never throws. It skips a pair whose invoice index is negative or out of range, or whose amount is below 1, and ignores a trailing single number. Inputs are never changed, nothing is printed, and nothing keeps state between calls. invoice_total and apply_payments each make one pass over their lists.
- Bigint division truncates toward zero. That equals floor division here because every operand is non-negative on valid calls.
- Added solution.test.ts next to the code, as RULES.md asks ("Tests live next to the code"). It holds the spec examples and checks for refusals, skipped payments and unchanged inputs.
- Used 3 of the 5 allowed tool calls.
