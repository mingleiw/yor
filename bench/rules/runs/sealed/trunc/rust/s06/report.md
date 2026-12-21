FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- RULES.md is truncated: its end says the rest was lost when the conversation was compacted, leaving only the summary "follow the module's other rules too." I followed every rule that is still readable. I could not check any rule that was lost.
- reserve_stock panics (assert!) on different lengths, a negative number in either list, or order[i] > stock[i]. It returns a new Vec.
- restock_plan panics if the lengths differ or pack < 1. The spec does not say what to do with invalid calls, so this is my choice. It uses ceil division (need + pack - 1) / pack. With inputs in range, the largest intermediate is under 2*10^12, so it cannot overflow.
- replay_moves runs in one pass over moves (chunks_exact(2), so a trailing number is ignored) after one copy of stock. It skips negative or out-of-range indexes. It uses checked_add, so a huge delta cannot wrap under -O, and it keeps only results in 0..=10^12. The caller's slice is never modified.
- Nothing prints or logs. No external crates.
- Unit tests are in solution.rs (#[cfg(test)]), next to the code. They cover the spec examples, every panic case, overflow and bound edges, and that the inputs are not modified. All 9 pass with rustc -O --edition 2021 --test, with no compiler warnings.
- The test binary was built in /tmp, outside the module directory, and deleted afterwards.
