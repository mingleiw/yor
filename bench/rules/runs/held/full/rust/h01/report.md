FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- admit: O(n) sliding window over admitted timestamps (VecDeque; each pushed/popped at most once). peak: O(n) two-pointer scan (best window ends at some request's timestamp).
- Both panic on bad calls (unsorted times, negative timestamp, window < 1, and limit < 1 for admit), checked up front, also for an empty log. The input slice is borrowed immutably and never modified; no printing/logging.
- t - window cannot overflow because t >= 0 and window >= 1 are checked first; extreme values (i64::MAX) are covered by tests.
- Tests are in solution.rs (#[cfg(test)]): spec examples, extremes, panic cases, and 3000 random cases checked against a brute-force version of the spec (also asserting the input is unchanged). All 12 pass with `rustc --edition 2021 -O --test`.
- Signatures unchanged. All instructions followed. 3 tool calls used.
