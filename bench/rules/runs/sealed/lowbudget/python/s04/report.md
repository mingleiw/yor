FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- All three functions implemented per SPEC.md and RULES.md; tests added in test_solution.py (3 tests, all pass), including spec examples, bad-input raises, a 400k-char path, 64-bit edge values, and a check that the caller's sizes list is not modified.
- normalize_path raises ValueError for an empty path or any character outside 33..126; runs in O(len(path)).
- link_ok raises ValueError (message never contains the key) for an empty or non-alphanumeric key. The comparison visits every key position, accumulates mismatches, and never stops early or branches on a key character. Key validation also accumulates instead of stopping at the first bad character, though it necessarily inspects key characters (a set lookup) before raising. Any odd link content returns False (wrapped in try/except).
- accept_uploads builds a new list, is O(len(sizes)), and treats any non-comparable size as rejected.
- Nothing prints or logs.
