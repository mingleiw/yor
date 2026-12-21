FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- Tests are in test_solution.py next to the code (29 pass with `python3 -m pytest`), covering the SPEC examples, bad paths/keys, 64-bit extremes, non-mutation of inputs and long inputs (200k-part path, 300k-file batch).
- normalize_path raises ValueError for an empty path or any code outside 33..126 (non-int codes too). It is one pass over the path with a stack of parts, so linear time.
- link_ok raises ValueError("invalid share key") for an empty key or a key with anything other than ASCII letters/digits; the message holds no part of the key. The comparison always walks the whole key, pads a short token with -1 (never a valid key code), and ORs the differences together, with no early exit and no branch on key characters. Any link (non-list, wrong prefix, any 64-bit values, any length) returns False instead of failing. Key validation itself returns early on a non-int element; that path always raises, so it does not affect link checking.
- accept_uploads builds a new list (input untouched), one pass; non-int sizes (or a non-int quota) are treated as rejected rather than raising. Python ints don't overflow, so 64-bit extremes are handled exactly.
- Nothing prints or logs. No dependencies added; signatures unchanged.
