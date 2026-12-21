FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- RULES.md is cut off mid-sentence ("... or a negative balance anywhere in `"). I read it as "anywhere in `balances`" and made transfer raise ValueError for that, along with src/dst out of range (negative indices count as out of range, no Python wrap-around), src == dst, amount < 1 and amount > balances[src]. Any further rules after the cut were not visible, so they may not be followed.
- apply_batch reuses transfer's checks and skips any group that raises; trailing 1-2 numbers are ignored. Python ints are unbounded, so 64-bit extremes in ops are handled without overflow.
- transfer and apply_batch never mutate the input list. richest returns the smallest index on ties.
- Tests are in test_solution.py next to the code: 14 pass (python3 -m pytest).
- Signatures unchanged; no third-party dependencies (pytest is test-only). Used 4 tool calls.
