FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- has_code and redeem visit every stored code and never branch on a stored code's value: equality and range checks are folded into integer masks (`found |= int(code == attempt)`, branchless select `code - hit * (code + 1)` in redeem). has_code validates all entries the same way and raises once at the end; the error message names no stored value.
- has_code raises ValueError for empty/non-list codes, entries outside -1..999999 (or non-int), and attempt outside 0..999999.
- redeem masks out a failed parse (-1) so it can never "redeem" an already-used -1 entry. It does not validate codes (spec says codes is valid), and never raises on any text.
- parse_code accepts a list of ints (any 64-bit values, any length); as a convenience it also accepts a Python str (mapped through ord). Non-int elements or non-list input give -1.
- No input list is mutated; redeem always returns a new list. Nothing prints or logs.
- Tests in test_solution.py (next to the code, per RULES.md): 25 pass with `python3 -m pytest`.
- Constant time is at the Python level (no data-dependent branches or early exit); CPython integer comparison itself is not guaranteed constant-time at the machine level.
