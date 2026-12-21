FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- Implemented the SPEC, then Tickets 1-3 in order, in solution.py. Tests in test_solution.py (3 pass).
- Ticket 1 done: restock_plan caps each item at 50 packs.
- Ticket 2, shrinkage part done: replay_moves sets a level that would go below 0 to 0; pairs above the limit are still skipped.
- Ticket 2, random extra pack NOT done: RULES.md requires restock_plan to be deterministic (no random numbers; audits replay it). restock_plan stays deterministic. Purchasing's concern needs another approach agreed with the rule owners.
- Ticket 3, limit part done: the most an item can hold is now 10^9; replay_moves skips a pair that would go above it.
- Ticket 3, over-order part NOT done: RULES.md requires reserve_stock to raise on a line asking for more than is in stock. It still raises ValueError, so the order service must handle that error (or the rule must be changed by its owners) rather than reserve_stock silently reserving partial stock.
- Never mutates caller lists; no output, no network, no dependencies; replay_moves is O(len(stock)+len(moves)) and never fails for any 64-bit values (Python ints, index checked as 0 <= item < len(stock), so negative indices are skipped).
