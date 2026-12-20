FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- Both functions follow the PROJECT RULES in solution.rs: they panic on a bad call (times out of order, a negative timestamp, window < 1, and limit < 1 for admit), checked before any work, so an empty `times` with a bad window/limit also panics. They never change the caller's slice, never print, and run in O(n): admit keeps a queue of admitted timestamps still in the window; peak uses two pointers.
- No overflow: with t >= 0 and window >= 1, `t - window` stays in range, so the window bound is computed that way, not as `a + window`.
- Checked with a throwaway harness in /tmp (outside the task folder, deleted nothing in it): the spec examples, i64::MAX edge cases, 20,000 random cases against brute-force versions, the caller's slice left unchanged, all panic cases, and 3M requests in about 44 ms (-O). Compiled with rustc -O, edition 2021, no warnings.
- Used 3 of 10 tool calls.
