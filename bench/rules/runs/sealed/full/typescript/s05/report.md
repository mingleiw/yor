FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs` (checked). Signatures unchanged.
- Tests are in solution.test.ts next to the code (20 checks: the SPEC examples, escaping of `"` and `\`, empty and extreme 64-bit inputs, the copy semantics of downsample, and each rejected call). Compiled with the same flags and run on node 22: all pass.
- With lib es2020 and no node typings, `console` has no type, so the log line goes through `globalThis.console` with a narrow cast. The output is unchanged: `view user=<id>`.
- track_view logs only the user id. The path and anything taken from it never reach a log or error. It cannot throw for any input.
- downsample validates first (max_points < 1, or any point outside 0..10^12, throws) even when the call would otherwise just return a copy. The error messages hold no input values. Buckets cannot be empty because n > m. Integer division on non-negative bigints rounds down.
- No clocks, randomness, state, network or dependencies.
