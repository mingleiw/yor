FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- reserve_stock panics on length mismatch, negative values in either list, or order > stock; returns a new Vec.
- restock_plan uses ceiling division; inputs are bounded by 10^12 so no overflow. It does not validate input (spec only defines valid calls); mismatched lengths are handled by zip (truncates).
- replay_moves copies the input, uses chunks_exact(2) (ignores a trailing number), checks index bounds and uses checked_add plus a 0..=10^12 range check, so it never panics; O(len(stock)+len(moves)).
- No output, no I/O, deterministic. Unit tests are in a #[cfg(test)] module in solution.rs; they were compiled with rustc -O --test in a temp dir outside the module folder (build artifact deleted).
