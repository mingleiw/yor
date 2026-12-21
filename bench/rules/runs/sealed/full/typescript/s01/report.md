FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- solution.ts compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- All RULES.md hard rules followed: line_total, invoice_total and late_fee throw RangeError on out-of-range input (invoice_total also on empty lines or length not a multiple of 3, and via line_total on any bad line); no input list is mutated (apply_payments copies `due`); no printing/logging; no clocks, randomness, state or network; invoice_total and apply_payments are single linear passes.
- apply_payments never throws: invalid index (negative or >= length, including any 64-bit value), amount < 1, non-bigint entries and a trailing odd entry are all skipped; balances floor at 0.
- late_fee caps the fee at amount_cents (so amount 0 gives fee 0 even after grace).
- Tests live next to the code in solution.test.ts (spec examples, boundaries, refusals, non-mutation, 2M-entry payment file ~0.1s); all pass. The test file declares a minimal `process` type because @types/node is not installed (no npm installs allowed); it uses Date.now only for timing in the test, not in the module.
