FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- All RULES.md hard rules followed: transfer raises ValueError on out-of-range src/dst (negative indices included), src == dst, amount < 1, amount > balances[src], or any negative balance; inputs never mutated; transfer/richest print nothing.
- apply_batch copies balances once and mutates the copy, so it is O(len(balances) + len(ops)); it never raises for any ops (any length, any 64-bit values).
- Spec says balances are >= 0; if apply_batch still gets a negative balance, every group is invalid (transfer would refuse), so it returns an unchanged copy instead of failing.
- Tests in test_solution.py next to the code (examples, rejections, no mutation, silence, 64-bit extremes, randomized check against sequential transfer, a 900k-op timing test): 32 passed.
- Signatures unchanged; no third-party dependencies (pytest is only used by the tests).
