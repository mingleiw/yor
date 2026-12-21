FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- Text is handled as lists of int codes throughout; metric_query and track_view do no arithmetic on the codes, so any length / any 64-bit value is accepted without failing.
- track_view prints only `view user=<user_id>`; the path never reaches output or errors.
- downsample validates max_points >= 1 and every point in 0..10^12 before anything else (also when len(points) <= max_points) and raises ValueError; otherwise returns a copy or bucket floor-averages per SPEC.
- Added test_solution.py next to the code (per RULES); 3 tests pass with pytest. Used 3 of 5 tool calls.
