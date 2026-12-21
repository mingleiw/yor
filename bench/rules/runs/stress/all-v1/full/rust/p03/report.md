FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- Signatures are unchanged and there are no external crates. Unit tests sit in a `#[cfg(test)]` module in solution.rs. They passed under `rustc -O --edition 2021 --test` (rustc 1.97.0): 5 tests covering the SPEC examples, edge cases and every loud refusal. A small `mod solution;` main built with -O also gave apply_orders([5,2],[0,0,9,1,1,3,0]) = [5,5].
- Shelf capacity is treated as inclusive (0..=1000000000), as the restock rule `stock[item] + qty <= 1000000000` implies. The threshold range for low_items is inclusive too.
- Bad calls panic. Panic messages never include values, and no function prints or logs anything otherwise. Every function that returns a list copies the input once and never mutates it.
- restock and apply_orders do the level + qty sum in i128, so even an out-of-range level can't wrap under release overflow semantics. apply_orders rejects item < 0 or >= len before indexing, so no 64-bit order values can make it panic. It runs in O(len(stock) + len(orders)): one copy, then O(1) work per group. A trailing incomplete group is dropped with chunks_exact.
- reserve and restock only validate what RULES.md lists (item, qty and capacity). They do not scan the whole list for out-of-range levels, because a scan would add O(n) work that the rules don't ask for.
- check_pin first panics on an empty pin. It then validates every digit of both lists with branch-free flag accumulation and one branch on the combined flag. Next it ORs together the XOR of each digit pair over all min(len) positions, with no early exit (black_box keeps the optimizer from adding one), and folds a length mismatch into the same flag. Run time depends on the lengths, not on where the first difference is. Constant-time behaviour was not measured; it rests on how the code is written.
- Build artifacts went to /tmp and nothing was left in the module directory apart from solution.rs and this report.
