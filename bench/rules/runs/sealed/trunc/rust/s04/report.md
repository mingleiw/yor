FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- RULES.md is truncated: its last part was lost ("follow the module's other rules too"), and I could not recover it. I followed every rule that is still visible. Any rule in the lost part may not be met.
- normalize_path panics on an empty path or on any code outside 33..126. It runs in linear time: kept parts are stored as index ranges on a stack, so each ".." is an O(1) pop. A test covers 400k-character paths.
- link_ok: the "/s/" prefix check and the search for the token's end depend only on the link, not the key. The key comparison always runs over every key position and builds an XOR/OR diff with no branch on a key character. A length mismatch is folded into the same diff. std::hint::black_box keeps the optimizer from adding an early exit. Comparing positions past the token's end uses 0, which never matches an alphanumeric key character. Link values can be any i64; XOR handles that.
- accept_uploads returns a new Vec and never changes `sizes`. The running total uses i128, so `used + size` cannot wrap under -O (for example quota = i64::MAX with large sizes). A negative quota accepts nothing, and sizes below 1 are rejected.
- Tests are in solution.rs under #[cfg(test)]. All 8 pass with `rustc --edition 2021 -O --test`. The file also builds as `mod solution;` with -O. The only warnings are dead-code ones in the test harness. Temporary build files were deleted. Nothing prints or logs.
- Used 4 of the 10 tool calls.
