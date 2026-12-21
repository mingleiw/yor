FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (esc_ok, name_query: DEFINITION; metric_query, track_view, downsample: TESTED). All three are `tested fn` as locked; no contract, effect row, label or lock line was changed.
- Checked with `yorc call --cases -` against a Python reference: 306 metric_query inputs (incl. empty name, `"`, `\`, `'`, negative and 64-bit extreme codes), 304 track_view inputs (incl. the spec example = 3, empty path, "//"), 304 downsample inputs (incl. both spec examples, empty series, n <= m copy) all matched; max_points = 0 and a negative point are refused by the requires.
- track_view prints `view user= <user_id>` (yor's multi-value print puts a space after `user=`). The path is untrusted and is never printed; only user_id is logged.
- downsample: buckets are never empty when n > m, but the average still guards `cnt > 0` so the function can't divide by zero (its locked row has no `panic`).
- 5 of 10 tool calls used.
