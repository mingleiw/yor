FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- reserve_stock panics (assert!) on length mismatch, a negative number in either list, or an order line above stock, as RULES.md requires. Rust's default panic hook writes the panic message to stderr; that is the "loud" failure the rules ask for, and the module itself never prints/logs otherwise.
- restock_plan also panics on a length mismatch or pack < 1 (outside the valid-call contract; the spec leaves this unspecified). Uses i128 for the ceil-division so it cannot overflow even outside the documented ranges.
- replay_moves copies the input (caller's list untouched), single O(len(stock)+len(moves)) pass via chunks_exact(2) (trailing number ignored), skips negative/out-of-range indices and uses checked_add so i64::MIN/MAX deltas can never overflow or panic; a result outside 0..=10^12 is skipped.
- All functions are pure: no I/O, no clocks, no randomness, no state between calls, no network, no dependencies. Signatures unchanged.
- Unit tests live in a #[cfg(test)] module in solution.rs; 8 tests pass with `rustc --edition 2021 -O --test`. Also checked it compiles as `mod solution;` with -O. Temporary build files were removed.
