FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (all three functions TESTED; they are locked as `tested fn`, so no proofs were attempted).
- Locked contracts, effects (none) and the lock line were left unchanged. I only added ensures (allowed by the lock): reserve_stock promises result[k] == stock[k] - order[k]; restock_plan promises 0 when stock >= min_level, otherwise the smallest p with stock + p*pack >= min_level.
- restock_plan uses ceiling division (need + pack - 1) / pack on positive values, so Euclidean `/` matches the usual result.
- replay_moves copies stock once and walks moves two at a time (a trailing unpaired number is ignored); a pair is applied only if 0 <= item < len(stock) and the new level is in 0..10^12. Values are unbounded `int`, so extreme 64-bit moves cannot overflow. Stays within the locked steps bound (about len(stock) + len(moves)/2).
- Checked by hand with `call` on the SPEC examples and edge cases (empty lists, 10^12 limits, i64 MIN/MAX moves, invalid indexes): all as expected.
