FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (verdicts: all three TESTED, as their locked claims are `tested fn`; blocking [], for_human [], assumptions []). Certificate: solution.done.json.
- Locked contracts, effects (none), steps bound and the lock line were left unchanged; only the bodies were written.
- Checked against a Python reference with `yorc call --cases -`: the spec examples plus 202 / 303 / 305 random and edge cases (pack = 1 and 10^12, levels at 0 and 10^12, moves with 64-bit extremes, negative and out-of-range items, a trailing unpaired number, initial stock above 10^12). All matched. Invalid reserve_stock calls (order > stock, length mismatch) are refused by the locked requires.
- restock_plan uses ceil((min_level - stock) / pack) via (need + pack - 1) / pack with need > 0, so Euclidean division is the same as floor here.
- replay_moves copies stock once and walks the pairs (len(moves)/2 passes), within the locked steps bound; a pair is skipped if the item is not a valid index or the new level would fall outside 0..10^12.
- The reference generator was kept outside the module, in /tmp/s06gen/gen.py.
