FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Final `python3 -m yorc next solution.yor --allow-tested` status: DONE (certificate solution.done.json). Verdicts: transfer PROVED, apply_batch TESTED, richest TESTED. No trusted functions; for_human and assumptions empty.
- transfer: claim changed from `tested fn` to `proved fn`. As a tested fn it came back WEAK (only 163 of 5000 random inputs met its requires, which can't be sampled directly). It is loop-free, so I proved it instead; this is a stronger claim, not a weaker one. I also added ensures pinning the result exactly (src loses amount, dst gains it, every other entry unchanged). No given contract was removed or weakened.
- apply_batch: copies the balances once and updates in place; it does not call transfer, because one call per group (each copying the array) would break the `steps <= 2*len(ops) + 2*len(balances) + 10` bound. A group is applied only if 0 <= src < n, 0 <= dst < n, src != dst, amount >= 1 and amount <= current balance[src]; otherwise skipped. A trailing incomplete group is ignored (loop runs while i + 2 < len(ops)). Uses unbounded int, so 64-bit extreme values in ops cannot overflow.
- richest: added ensures that the result is a maximum and that every earlier index is strictly smaller (smallest index on ties), with matching loop invariants.
- Spot checks with `yorc call`: transfer([5,0],0,1,3)=[2,3]; apply_batch([5,0],[0,1,3,0,1,9,1,0])=[2,3]; apply_batch on empty ops, negative/out-of-range/i64-max indexes, src==dst, over-balance amounts all skipped correctly; richest([3,7,7])=1, richest([9,1,9])=0.
- Tool calls used: 5 of 10.
