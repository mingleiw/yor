FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- RULES.md is cut off ("the rest of this file was lost when the conversation was compacted ... follow the module's other rules too"). I could not see those other rules, so I followed only the ones shown, plus the spec. If the missing part adds requirements, this code has not been checked against them.
- Where the visible rules left room, I picked the cautious choice: track_view logs only `view user=<id>` and never the path text; downsample checks max_points and every point before the "already short enough" copy, so a bad call is refused even when no shrinking is needed.
- downsample throws RangeError for max_points < 1 or any point outside 0..10^12. metric_query and track_view have no throwing paths (no recursion, no number conversion of user values).
- The compile flags have no DOM or node typings, so solution.ts declares `console` locally (`declare const console`). There is no runtime effect; node supplies the real console.
- Tests are in solution.test.ts next to the code (19 checks: spec examples, escaping, empty/odd input, extreme 64-bit values, error cases, copy-not-alias). Both files compile with `tsc --strict --target es2020 --lib es2020 --module commonjs` and give no errors. All tests pass on node 22.
- Tool calls used: 4 of 10.
