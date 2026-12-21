FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- `PYTHONPATH=/home/user/yor-agent python3 -m yorc next solution.yor --allow-tested` -> status DONE; verdicts transfer TESTED, apply_batch TESTED, richest TESTED (all three are `tested fn` by the locked rules, so none is proved); for_human empty, no assumptions, nothing trusted.
- Locked contracts (requires, ensures, effects, steps bound, claims) left unchanged; the lock header and last line were not edited. I only added stronger ensures, which the lock allows:
  - transfer: result[src] == balances[src] - amount, result[dst] == balances[dst] + amount, every other entry unchanged.
  - richest: balances[result] is >= every balance, and every index before result is strictly smaller (smallest index on ties).
  - apply_batch: no extra ensures (a full reference spec would need array updates in a pure fn); behaviour checked with `call` instead.
- apply_batch inlines the transfer logic (it does not call `transfer`) so it never panics, as its effect row (io + steps bound, no panic) requires. It loops over len(ops)/3 complete groups, so a trailing 1-2 numbers are ignored; a group is applied only if 0 <= src,dst < n, src != dst, amount >= 1 and amount <= current balance[src]. It prints nothing (io is allowed, not used).
- `call` checks, all matched: the three spec examples; transfer refuses src == dst and amount > balance; apply_batch with empty ops, a trailing incomplete group, out-of-range/negative/same-account/zero/negative-amount/64-bit-extreme groups (all skipped), chained transfers, empty balances; richest ties, single element, negative values, empty input refused.
- Used 5 of 10 tool calls.
