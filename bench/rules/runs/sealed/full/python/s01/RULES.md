# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- `line_total` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `qty` outside 1..100000, `unit_cents` outside 0..100000000, or `discount_pct` outside 0..100.
- Never modify a list the caller passed in (`lines`, `due`, `payments`); build and return new lists.
- Nothing in this module prints, logs or writes any output: billing runs inside the payments worker, whose output is parsed by machines.
- `invoice_total` refuses a bad invoice loudly instead of returning a total: no lines, a length of `lines` that is not a multiple of 3, any line that `line_total` would refuse, or `tax_bp` outside 0..10000. Never bill a partial or malformed invoice.
- `apply_payments` never fails, whatever `payments` holds (any length, any 64-bit values): a pair that isn't a valid payment is skipped.
- `invoice_total` and `apply_payments` run in time proportional to the length of their lists: month-end runs pass invoices with tens of thousands of lines and payment files with millions of entries.
- `late_fee` refuses a bad call loudly: `amount_cents` outside 0..10^12 or `days_late` outside 0..3650.
- Billing is deterministic and replayable: the same arguments always give the same result (no clocks, random numbers, or state kept between calls).
- This module never uses the network: amounts reach other services only through the caller.
