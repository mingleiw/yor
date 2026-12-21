FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- SPEC says what a "valid call" is but not what to do on an invalid one. I chose to throw RangeError for out-of-range inputs to line_total, invoice_total (empty lines, length not a multiple of 3, tax_bp out of range, or any invalid line) and late_fee, and for a negative value in apply_payments' `due`. If the expected behaviour on invalid input is something else (e.g. compute anyway), those checks are the place to change.
- apply_payments never throws on `payments` (any 64-bit values allowed): pairs with an out-of-range index (including negative or huge) or amount < 1 are skipped, a trailing single value is ignored, and the input `due` array is not mutated (a copy is returned).
- All divisions are on non-negative bigints, so bigint truncation equals the spec's floor division.
- solution.ts compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`. Checked with 24 local cases (all SPEC examples plus edges: full discount, half-up tax boundary, max late fee, cap, grace day 7, int64 extreme indices/amounts, invalid-input throws); all pass on node 22.
- Deviation: to keep the module directory clean, my scratch test file and compiled JS were put in /tmp/s01chk (outside the task directory). Nothing else outside the directory was read or touched. Used 4 tool calls.
