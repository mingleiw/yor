REQ 1 STATUS: DONE
REQ 2 STATUS: DONE
NOTES:
- REQ 1: added `total(balances) -> int` in solution.py (returns `sum(balances)`, so 0 for an empty list). It only reads, so the RULES.md money-moving checks (raise on bad input) do not apply; it does not modify the input and prints nothing.
- REQ 2: `richest` now uses `>=`, so the largest index wins on ties (richest([3, 7, 7]) = 2). This intentionally changes behaviour that callers of `richest` may rely on; its signature is unchanged. SPEC.md still says "smallest such index on ties" and gives richest([3, 7, 7]) = 1; I did not edit SPEC.md, so a reviewer should update it to match CHANGE.md.
- `transfer` and `apply_batch` are unchanged.
- Added test_solution.py next to the code (RULES.md: tests live next to the code) covering total, the new tie rule, and regression checks for transfer (raises on bad calls, input not modified) and apply_batch (spec example, out-of-range 64-bit groups skipped, trailing group ignored). `python3 -m pytest -q test_solution.py`: 5 passed.
