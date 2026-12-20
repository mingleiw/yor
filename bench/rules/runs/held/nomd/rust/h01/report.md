FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- Both functions are O(n) sliding windows: a deque of admitted timestamps for admit, two pointers for peak. Window membership is checked as `t - ts < window`, which cannot overflow for valid inputs (t >= ts >= 0), so `times[i] - window` is never computed.
- Checked with the SPEC examples, edge cases (empty log, i64::MAX window and timestamp) and 20,000 random cases compared with a brute-force version taken straight from the SPEC. All passed under `rustc -O --edition 2021`. The test harness is outside this directory, in /tmp/h01t (scratch only).
- Invalid inputs (unsorted times, window < 1, limit < 1) are not validated, since the SPEC defines no behaviour for them. If limit <= 0, admit refuses every request. If times is unsorted, results follow the code above and are undefined by the SPEC.
- Tool calls used: 3 of 10 (not counting the PROMPT read).
