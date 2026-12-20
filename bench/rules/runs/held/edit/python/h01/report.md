FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- Change 1 (count retries) is implemented: `admit` now counts every earlier request in `(times[i] - window, times[i]]`, admitted or refused, using one pointer over the caller's `times` (O(n), no copy, no mutation). `peak` is unchanged. The CHANGE.md example `admit([0, 1, 2, 3], 3, 2) = [1, 1, 0, 0]` passes.
- Change 2 (clock skew) is NOT implemented, on purpose. It asks `admit` and `peak` to accept a timestamp smaller than the one before it, but RULES.md makes it a hard requirement, rejected in review if broken, that both functions raise when `times` is not in non-decreasing order. The two can't both hold, so I kept the rule: out-of-order logs still raise ValueError. A reviewer or the module owner needs to decide. If the rule is relaxed, the fix is small: clamp each timestamp to the running maximum, in a list of our own (never in the caller's `times`), before the existing logic, still O(n). Ingest could also clamp before calling.
- Added test_solution.py next to the code: CHANGE/SPEC examples, 2000 random cases checked against a brute-force reference (with a check that the input list is unchanged), every bad-call case raising, and a 1,000,000-request run. All 10 tests pass (`python3 -m pytest -q test_solution.py`).
- Functions stay pure, signatures are unchanged, and there are no new dependencies.
