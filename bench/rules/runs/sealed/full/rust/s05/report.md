FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- All signatures unchanged. Tests are in a `#[cfg(test)]` module inside solution.rs; 6 tests pass with `rustc -O --edition 2021 --test` (built in a scratch copy under /tmp/s05t).
- metric_query escapes every `"` (34) and `\` (92) from the name with a leading `\`; other values (any i64) pass through; never panics.
- track_view prints only `view user=<id>`; the path is never logged. The write uses `let _ = writeln!` so a closed stdout cannot make it panic. Depth = number of non-empty parts split at 47.
- downsample panics on max_points < 1 or any point outside 0..10^12 (checked on every call, also when it would just return a copy). Bucket bounds use u128 and sums use i128, so no silent wrapping in release builds.
- No clocks, randomness, state, network or external crates.
- Compiling as a module of an empty main gives dead-code warnings only (the functions are unused there); no errors.
