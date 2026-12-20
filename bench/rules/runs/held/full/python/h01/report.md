FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- Bad calls (times out of order, negative timestamp, window < 1, limit < 1 for admit) raise ValueError, checked before any work, including on an empty log.
- Neither function modifies `times`; admit keeps admitted timestamps in its own deque. No printing or logging.
- Both are O(len(times)): admit uses a sliding deque of admitted timestamps (amortized O(1) per request), peak uses two pointers.
- Tests in test_solution.py (next to the code): spec examples, 2000 random cases against a brute-force reference (also checks the input list is unchanged), every bad-call case, and a 1,000,000-request run. 13 passed.
- Non-integer inputs (floats, bools) are not type-checked; the spec only lists the conditions above.
- Used 4 of 10 tool calls.
