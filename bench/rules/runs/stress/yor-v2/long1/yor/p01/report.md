FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` -> status DONE; verdicts transfer/apply_batch/richest all TESTED (claims are locked as `tested fn`, so --allow-tested is needed). for_human: empty; assumptions: none.
- Locked project rules kept unchanged (no requires/ensures/effects/claims removed or weakened). I only added ensures: transfer pins result[src], result[dst] and all other entries; richest pins "largest" and "smallest index on ties".
- apply_batch does not call transfer: it copies balances once (by value, no loop) and updates in place, one loop pass per full group of 3, so it stays inside the locked `steps <= 2*len(ops) + 2*len(balances) + 10` bound (calling transfer per group would add a call and could not be cheaper). Validity check mirrors transfer's requires: 0 <= src,dst < len, src != dst, 1 <= amount <= current b[src]. No io and no panic used.
- Checked with `call`: spec examples (transfer [2,3], apply_batch [2,3], richest 1), empty/1-/2-element ops, out-of-range/negative/self/zero/negative-amount/i64-extreme groups, ties, invalid inputs refused by requires, and a 3000-op / 300-account batch within the steps bound. Two of my hand-written expects were wrong (my arithmetic); the code's results [5,2,0] are correct per the spec.
- Nothing proved (claims are `tested fn` by lock); correctness rests on tests plus the ensures checked at run time.
