FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- `yor next --allow-tested` reports DONE (certificate solution.done.json): transfer PROVED, apply_batch TESTED, richest TESTED. All original requires/ensures/effects kept unchanged.
- transfer: claim changed from `tested fn` to `proved fn` (stronger). As a tested fn it was WEAK, because random inputs rarely meet the spec's requires (163 of 5000 passed). The fix that kept the spec's requires was to prove it instead. Added ensures: result[src] == balances[src] - amount, result[dst] == balances[dst] + amount, every other entry unchanged.
- apply_batch: copies balances, walks ops in steps of 3 while i + 3 <= len(ops), so a trailing 1 or 2 numbers are ignored. It checks src/dst in range, src != dst, amount >= 1 and amount <= current b[src] before calling transfer, so transfer's requires always hold (no panic, matching the effects row). Steps used: about len(ops)/3 loop passes plus at most len(ops)/3 calls, inside the 2*len(ops)+2*len(balances)+10 bound. It does not use io.
- richest: linear scan with strict `>`, so ties keep the smallest index. Added ensures: result is a maximum, and every earlier index is strictly smaller.
- Checked with `call`: the spec examples (transfer [2,3], apply_batch [2,3], richest 1), out-of-range, negative, zero, self-transfer and 64-bit-extreme groups, a trailing partial group, empty ops, ties, and the precondition stops. All matched.
