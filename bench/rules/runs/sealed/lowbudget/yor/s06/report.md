FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` returns DONE; all three functions are TESTED (claims were `tested fn` in the locked file), not proved.
- Spec examples checked with `yorc call`: reserve_stock([5,3],[2,3]) = [3,0]; restock_plan([3,10,0],[10,10,1],4) = [2,0,1]; replay_moves([5,0],[0,-2,1,-1,1,4,7]) = [3,4]. Also checked a replay that hits exactly 10^12 and skips a negative item index.
- Locked contracts, effects (none) and the steps bound on replay_moves were left unchanged; only the bodies were written. replay_moves has a loop invariant/decreases added.
- restock_plan uses ceiling division (deficit + pack - 1) / pack on unbounded ints.
