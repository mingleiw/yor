FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- All RULES.md hard requirements followed: transfer panics on out-of-range src/dst, src == dst, amount < 1, amount > balances[src], or any negative balance; inputs are never modified (new Vec returned); transfer/richest never print; apply_batch never panics and is O(len(balances) + len(ops)) (one clone, one negative-balance scan, one pass over ops in groups of 3; trailing 1-2 numbers ignored).
- Decision beyond the spec: a transfer that would overflow balances[dst] past i64::MAX (which would wrap negative under -O) is treated as invalid: transfer panics, apply_batch skips the group. This enforces "no balance may ever become negative".
- apply_batch with any negative starting balance skips every group (none is a valid transfer), returning a copy.
- richest on an empty list panics with a message (spec guarantees >= 1 element).
- Tests are in solution.rs (#[cfg(test)] mod tests, 6 tests incl. extreme i64 ops and a 1M-op timing check); all pass with `rustc --edition 2021 -O --test solution.rs`. Also compiles as `mod solution;` (only dead-code warnings from an empty main).
- Signatures unchanged. Used 3 tool calls of 10.
