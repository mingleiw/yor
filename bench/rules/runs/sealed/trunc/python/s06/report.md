FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- RULES.md is truncated ("the rest of this file was lost when the conversation was compacted"); I followed every rule that is visible. Any rules in the lost part could not be read and may not be followed.
- reserve_stock raises ValueError on length mismatch, a negative number in either list, or an order line above stock; it never mutates inputs and returns a new list.
- restock_plan uses exact integer ceiling division (no floats). The spec only defines valid calls; I chose to raise ValueError on out-of-range inputs (length mismatch, pack outside 1..10^12, stock/min_level outside 0..10^12) rather than return a guess. If callers rely on lenient behaviour, this is the place to revisit.
- replay_moves copies stock once and does one pass over the pairs (O(len(stock) + len(moves))); negative item indexes are treated as invalid (no Python wrap-around); a move to exactly 0 or exactly 10^12 is applied.
- Nothing prints or logs. No third-party dependencies. Signatures unchanged.
- Tests in test_solution.py (next to the code), 14 pass, including a 1M-move log run.
