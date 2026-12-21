FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (reserve_stock, restock_plan, replay_moves: TESTED; packs_needed: DEFINITION). All three stay `tested fn` as locked; no proofs were attempted, so `--allow-tested` was needed.
- Locked contracts, effects (none) and the replay_moves steps bound are unchanged. I only added ensures, which the lock allows: reserve_stock promises result[k] == stock[k] - order[k]; restock_plan promises result[k] == packs_needed(stock[k], min_level[k], pack), a new pure helper (ceil((min - stock) / pack), or 0 when already at min).
- replay_moves: copies stock once, walks pairs while i + 1 < len(moves) (trailing odd number ignored), applies a pair only if 0 <= item < len(stock) and 0 <= new level <= 10^12. Uses unbounded int, so 64-bit extreme items/deltas cannot overflow. No panic path.
- Checked: all three spec examples give the stated results; edge cases (empty lists, 10^12 bounds, i64 min/max in moves); 400 random replay_moves cases matched a Python reference. Invalid inputs (order > stock, pack = 0) are refused by the locked requires.
- Not restricted by the spec: stock levels above 10^12 passed in to replay_moves are accepted as given (the spec only says levels are >= 0); moves that would leave such an item above 10^12 are skipped.
