FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- transfer raises ValueError on any bad call: src/dst out of range (negative indices are rejected explicitly, since Python would accept them), src == dst, amount < 1, amount > balances[src], or any negative balance in the input. It always returns a new list.
- apply_batch copies balances once and updates that copy in place, so it runs in O(len(balances) + len(ops)); it never raises, skips invalid groups, ignores a trailing 1- or 2-number group, and if the input already holds a negative balance it skips every group (no group can be a valid transfer then) and returns a copy.
- richest returns the smallest index of the maximum; it assumes a non-empty list as the spec states (an empty list returns 0 rather than raising).
- None of the functions print, log or mutate caller lists. Signatures unchanged; no third-party dependencies.
- Tests added in test_solution.py next to the code (15 tests, all pass with pytest), including the spec examples, all rejection cases, 64-bit garbage ops and a 1.8M-number batch.
