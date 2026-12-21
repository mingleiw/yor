FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- reserve_stock raises ValueError on a length mismatch, a negative number in either list, or an order line above stock; returns a new list.
- restock_plan uses exact integer ceiling division (no floats), so it is right up to 10^12. It also raises ValueError on a length mismatch or pack < 1. The spec does not define invalid calls, so that choice is mine.
- replay_moves copies the input, ignores a trailing unpaired number, treats only 0 <= item < len(stock) as a valid index (a negative item is skipped, not read Python-style from the end), and applies a pair only if the new level is in 0..10^12. It runs in O(len(stock) + len(moves)) and never raises for int inputs.
- Nothing prints or does I/O; there is no state, randomness or network use.
- Tests are in test_solution.py next to the code (8 pass under pytest). 3 tool calls used.
