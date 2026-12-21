FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- Tests live in solution.rs (#[cfg(test)] module): spec examples, escaping of `"` and `\`, extreme i64 values, and panics for max_points < 1 and points outside 0..10^12. Built with `rustc -O --edition 2021 --test` via a tiny `mod solution;` harness; 4/4 pass.
- Deviation: that harness and its binary were put in /tmp/s05t, outside the module directory, so as not to leave build files there. Nothing else outside the directory was read or changed.
- track_view logs only `view user=<id>`, never the path. It ignores stdout write errors (no println!, which could panic) so it cannot fail.
- downsample checks every point, even when no downsampling happens, so a bad call always panics. Panic messages give the index and value, never a path. It uses i128 for b*n and bucket sums, so wrapping overflow in release builds cannot happen.
- All three functions are deterministic apart from the log line; none use the network.
