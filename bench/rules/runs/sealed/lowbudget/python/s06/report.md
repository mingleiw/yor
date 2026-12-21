FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- reserve_stock raises ValueError on length mismatch, any negative number in either list, or order[i] > stock[i]; returns a new list.
- restock_plan uses integer ceiling division (no floats, exact up to 10^12); it also raises ValueError on mismatched lengths or pack < 1 (outside the spec's valid range).
- replay_moves copies stock, walks pairs once (O(len(stock)+len(moves))), skips pairs with an index outside 0..len-1 (negative indices are not treated as valid) or a new level outside 0..10^12; ignores a trailing unpaired number; never raises.
- No input lists are modified, nothing prints, no randomness/clock/network.
- Added test_solution.py next to the code (per RULES); 7 tests pass, including the spec examples.
