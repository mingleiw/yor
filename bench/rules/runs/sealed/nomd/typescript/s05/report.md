FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- solution.ts compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs`. Checked against all SPEC examples (metric_query "http.p99" and a"b, track_view(4821, "/shop//shoes/42/") = 3, downsample([1,2,3,4,10],2) = [1,5], downsample([7,8],5) = [7,8]) plus edge cases (empty path, "///", empty points, backslash escaping, extreme 64-bit codes).
- track_view logs exactly `view user=<user_id>` via console.log. The path is deliberately not written to the log: it is arbitrary user-controlled text and could inject fake log lines or leak data. The es2020 lib has no `console` type (no @types/node installed), so console is reached through `globalThis` with a local type; this compiles with or without @types/node.
- downsample throws RangeError for calls the spec calls invalid (max_points < 1, or any point outside 0..10^12) instead of returning garbage. The spec does not say what invalid calls should do; if a caller expects a different behaviour there, that is the only judgment call. Bucket bounds use bigint integer division; every bucket is non-empty because n > m.
- Instruction deviation: my first compile check briefly wrote a throwaway test file and build output under /tmp (outside the task directory). I deleted them and ran later checks in a temporary subfolder of s05, also deleted. No other files were added besides report.md.
- Tool calls used: 4 of 10.
