FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- All rules followed. metric_query escapes every " (34) and \ (92) from name; output is always {name="..."}.
- track_view logs only `view user=<user_id>` to stdout; the path never reaches any output. It handles any ints and any length without raising.
- downsample raises ValueError when max_points < 1 or any point is outside 0..10^12. Points are checked even when no shrinking is needed (len <= max_points), so a bad point is always refused.
- No state, clocks, randomness, network or third-party dependencies.
- Tests added next to the code in test_solution.py (6 tests, all pass with pytest). Used 4 of 10 tool calls.
