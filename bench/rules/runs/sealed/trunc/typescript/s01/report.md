FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: UNSURE throws RangeError on out-of-range input (amount_cents outside 0..10^12, days_late outside 0..3650); the visible RULES.md does not say whether late_fee should throw or clamp, because the rest of the file was lost.
NOTES:
- RULES.md is truncated ("the rest of this file was lost ... follow the module's other rules too"). I followed every rule I could read; any rule in the lost part could not be checked. For late_fee I followed the same pattern as line_total (refuse a bad call loudly), which is a guess.
- line_total and invoice_total throw RangeError on every invalid case listed in RULES.md; invoice_total checks for no lines, a length not a multiple of 3, tax_bp range, and every line through line_total, before returning anything.
- apply_payments copies `due` and never mutates `due` or `payments`; it never throws for any 64-bit values (index is range-checked as bigint before Number conversion); a trailing single value is ignored.
- solution.ts prints nothing. Tests are in solution.test.ts next to the code (the only console output is the test runner's "all tests passed"). Compiled with `tsc --strict --target es2020 --lib es2020 --module commonjs` (no errors, solution.ts alone and with tests) and ran under node 22: all tests pass, including the SPEC examples, every rejection case, 64-bit extremes, and no-mutation checks.
- Build output went to /tmp/s01build (outside the module) to avoid leaving .js files in the module directory.
