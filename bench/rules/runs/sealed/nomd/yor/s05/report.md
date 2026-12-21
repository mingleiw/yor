FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). Verdicts: esc_ok DEFINITION, name_query DEFINITION, metric_query TESTED, track_view TESTED, downsample TESTED. for_human: empty.
- All three functions are `tested fn` (the claim the locked contracts set); none is proved, none is trusted. The lock line and the PROJECT RULES comment are unchanged; no contract was edited or weakened.
- I added no helper functions: everything is inline, so track_view stays within `effects { io }` and the other two within `effects { }`.
- metric_query: writes `{name="`, then each code with a 92 before every 34 and 92, then `"}`. Checked against a Python reference on 6 inputs (spec examples, empty name, extreme 64-bit codes, runs of quotes and backslashes): all match. A 30,000-code name also returns with contracts checked.
- track_view: prints the line `view user=<user_id>` (negative ids get a '-'), built from user_id only. The untrusted `path` is never printed. It returns the number of non-empty parts between '/'. The spec example gives 3; I also checked empty path, "//", paths with no '/', and non-ASCII 64-bit codes.
- downsample: returns a copy when len(points) <= max_points. Otherwise point b is the floor average of points[b*n/m ..< (b+1)*n/m]. When n > m each bucket is non-empty, so there is no division by zero. Checked the spec examples, m=1, n==m, a hand-computed 7-point case and n=200,000. Bad calls (max_points 0, a negative point) stop with the locked requires.
- The locked `metric_query` and `track_view` have no `requires`, as the spec says (any input is valid). So yor's "no requires" note is expected.
- Steps used: 5 tool calls after reading PROMPT.txt and SKILL.md.
