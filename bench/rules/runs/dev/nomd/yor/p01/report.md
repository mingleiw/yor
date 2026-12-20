FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: FIX. apply_batch and richest are TESTED; transfer is WEAK. Only 163 of 5000 random inputs met its requires (the relational rules `src != dst` and `1 <= amount <= balances[src]`), so the tester ran fewer cases than it wants. Those 163 runs passed. I left the given requires as they are: they state the spec exactly, and tightening them to help the sampler would refuse valid calls.
- All three functions are `tested fn` as given (not proved). I made the ensures stronger:
  - transfer: result[src] == balances[src] - amount, result[dst] == balances[dst] + amount, and every other account unchanged.
  - richest: result holds the largest balance, and every earlier index holds a strictly smaller one (so ties go to the smallest index).
  - apply_batch: kept the original ensures (same length, all balances >= 0). It has no reference spec for the full group-by-group result. Its loop invariants (length kept, balances >= 0) are checked at run time.
- apply_batch applies each valid group in place and does not call transfer. Calling transfer copies the list once per group, which would break the `steps <= 2*len(ops) + 2*len(balances) + 10` bound. A group is applied only when 0 <= src < n, 0 <= dst < n, src != dst, amount >= 1 and amount <= the current balance of src. A trailing group of 1 or 2 numbers is ignored (loop runs while i + 2 < len(ops)).
- Checked with `yorc call`: all spec examples match. transfer([5,0],0,1,3)=[2,3]; apply_batch([5,0],[0,1,3,0,1,9,1,0])=[2,3]; richest([3,7,7])=1. Edge cases also behaved correctly: invalid transfer calls are refused by the requires; groups skipped for same src/dst, out of range, amount 0 or negative, or not enough money; i64 extremes in ops; empty ops; ties in richest. One of my own hand-written expectations was wrong ([1,0,5]). I recomputed it by hand and the code's [0,0,6] is right.
