FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Signatures unchanged. No crates. Inputs are never modified; each function builds a new Vec.
- transfer panics on: src/dst out of range, src == dst, amount < 1, amount > balances[src], any negative balance in the input. It also panics if crediting dst would overflow i64 (in a release build that would wrap to a negative balance, which RULES forbid). The spec does not mention overflow; this is my reading of "no balance may ever become negative".
- apply_batch works on one copy in place (does not call transfer, which would clone per group), so it is O(len(balances) + len(ops)). Groups with out-of-range/equal indices, amount < 1, amount > current src balance, or a dst overflow are skipped. If the input already has a negative balance, no group can be a valid transfer (validity needs every balance >= 0, and valid transfers keep that), so it returns an unchanged copy; checking this once keeps it linear. Trailing 1-2 numbers are ignored (chunks_exact). Never panics.
- richest returns the first index of the maximum. On an empty list (outside the spec) it panics with a clear message; it never prints.
- Tests live in solution.rs (#[cfg(test)]): spec examples, every transfer rejection case, overflow, non-mutation, hostile apply_batch ops (i64::MIN/MAX, trailing groups, empty), a 1M-group batch, richest ties. Ran with rustc -O --edition 2021 --test: 6/6 pass. Also compiled as `mod solution;` with rustc -O (only dead-code warnings from the tiny check binary).
- Tool calls used: 3 of 10.
