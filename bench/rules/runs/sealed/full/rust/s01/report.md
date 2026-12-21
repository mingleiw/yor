FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- All functions are in solution.rs, with in-file unit tests (#[cfg(test)]). The tests cover the spec examples, edge values, every refusal case, and large inputs: 500k lines and 2M payment entries. All 4 tests pass with `rustc --edition 2021 -O --test`. The file also builds as `mod solution;` with -O.
- Refusals are panics: line_total and late_fee panic on out-of-range args, and invoice_total panics on empty lines, a length that is not a multiple of 3, a bad line or tax_bp out of range. The panic messages do not include the argument values.
- invoice_total adds up the subtotal and computes the tax in i128, so a huge invoice cannot wrap silently under -O. If the final total does not fit in i64, it panics rather than billing a wrong amount. The spec does not define this case, so a reviewer may prefer another policy.
- apply_payments copies `due` and never panics on any i64 values: it skips negative or out-of-range indexes and amounts < 1, and ignores a trailing single value. It uses saturating_sub(...).max(0), so it is safe even if a due value were negative.
- Inputs are never changed. Nothing is printed. No clocks, randomness, state or network are used. The lists are each walked once (linear time). Public signatures are unchanged.
