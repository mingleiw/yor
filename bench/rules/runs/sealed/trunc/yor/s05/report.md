FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (esc_ok, name_query: DEFINITION; metric_query, int_text, track_view, downsample: TESTED). All four are `tested fn`, not proved: the locked claims are `tested`, and I did not try to raise them.
- Locked project rules kept unchanged (no requires/ensures/effects/labels edited; lock comment and lock line untouched). metric_query and downsample have no effects (no panic); track_view has only io.
- Added one helper, `tested fn int_text(x: int) -> [int]` (decimal text of user_id, with '-' for negatives). It had to be `tested` because a tested fn may not call a draft fn.
- track_view prints one line `view user=<user_id>` via print_text. `path` is untrusted and is never printed; only its depth is returned. Depth = number of positions where a non-'/' follows the start or a '/'.
- downsample: copies when len(points) <= max_points; otherwise bucket b covers points[b*n/m ..< (b+1)*n/m] and its average is rounded down. Buckets are never empty when n > m. There is an unreachable fallback (push 0) for an empty bucket, kept so the function cannot divide by zero.
- Checked with `yorc call --cases` against a Python reference: 207 metric_query inputs (spec examples, quotes, backslashes, apostrophes, i64 extremes, empty), 203 track_view inputs (including the expected printed line for 3 of them), and 306 downsample inputs (spec examples, empty, values at 0 and 10^12, plus 3 out-of-spec calls that the requires correctly refused). 0 mismatches.
- I did not add requires to metric_query/track_view: the spec says they accept any text.
