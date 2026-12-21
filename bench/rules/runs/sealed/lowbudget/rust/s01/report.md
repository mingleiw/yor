FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- Invalid inputs panic via assert! (line_total, invoice_total, late_fee), per RULES.md. apply_payments never panics: bad pairs (negative/out-of-range index, amount < 1) are skipped, trailing odd entry ignored.
- invoice_total sums and computes tax in i128 so large invoices can't silently wrap under -O (subtotal * tax_bp can exceed i64); it panics if the final total doesn't fit in i64 rather than return a wrong value.
- Inputs are never mutated (apply_payments copies `due`). No output, no clocks/randomness/network. Both list functions are linear.
- Tests live in a #[cfg(test)] module in solution.rs (spec examples + edge/panic cases); ran with `rustc --edition 2021 -O --test`: 2/2 pass.
