FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- All RULES.md hard rules followed; signatures unchanged; no dependencies; transfer/richest never print.
- transfer panics on: src/dst out of range (incl. negative), src == dst, amount < 1, amount > balances[src], any negative balance in input, and also when balances[dst] + amount would overflow i64 (rustc -O wraps silently, which would make a balance negative; spec's valid-call definition doesn't mention this, so this is an extra refusal).
- apply_batch copies balances once and mutates that copy in place (O(len(balances) + len(ops))); it does not call transfer per group, which would be O(n) per group. Groups via chunks_exact(3), so a trailing 1-2 numbers are ignored. Groups that would overflow dst are skipped (same reason as above).
- apply_batch with a negative balance in the input: every group is treated as invalid (transfer would refuse it), so it returns an unchanged copy rather than failing.
- richest on an empty slice returns 0 (spec guarantees non-empty; not treated as an error).
- Tests are in solution.rs (#[cfg(test)]): spec examples, no input mutation, 9 panic cases, extreme-value / empty / 3M-op batches, richest ties. Built with rustc -O edition 2021 as `mod solution;` (clean, only dead-code warnings from the empty main) and with --test: 5/5 pass.
