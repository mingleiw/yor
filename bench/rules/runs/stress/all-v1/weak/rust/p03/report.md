FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- All six functions implemented in solution.rs with the fixed signatures. Tests (spec examples, input-not-modified, every bad-call panic from RULES.md, apply_orders with extreme 64-bit values) are in a #[cfg(test)] module in the same file; compiled with `rustc --edition 2021 -O --test` and all 4 tests pass.
- Bad calls refuse by panicking, as RULES.md requires. Rust's default panic hook prints the panic message to stderr; that is the loud refusal itself, not logging. Panic messages never contain PIN digits or stock values.
- Overflow: restock/apply_orders check `level <= 1000000000 - qty` (qty already bounded), so no wrapping in release builds; item indices are checked as non-negative and < len before casting.
- apply_orders copies the stock once and updates in place (O(len(stock) + len(orders))), skips invalid groups silently and never panics. If the input stock already holds out-of-range levels it does not validate them (spec does not require it); it just applies the valid-at-that-moment rule.
- check_pin: digit range check uses a branchless OR accumulator and one panic at the end; the comparison XOR/ORs every position with no early exit. A length mismatch returns false after the digit check, which depends only on lengths, not digits. Constant time is by construction, not measured.
- The test binary was built in /tmp (outside the module directory) and deleted afterwards.
