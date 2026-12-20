FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
FN refused_line STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (transfer, refused_line, apply_batch, richest all TESTED; none are proved or trusted, as in the original file).
- Fee (CHANGE 1): in apply_batch, a valid group where neither src nor dst is account 0 needs b[src] >= amount + 1. It takes amount + 1 from src, gives amount to dst and 1 to account 0. Groups that touch account 0 need only b[src] >= amount and pay no fee. transfer is unchanged.
- Visibility (CHANGE 2): every group apply_batch skips (out-of-range or equal accounts, amount < 1, or not enough balance) prints `REFUSED <src> <dst> <amount>` with print_text. Negative numbers get a leading '-'. A trailing incomplete group is ignored without printing, because the spec says it is ignored, not refused. transfer prints nothing: its refusals are precondition failures, it has no `io` effect, and CHANGE says transfer does not change.
- New helper `refused_line` (tested fn, no effects) builds the log line. It has no loop on purpose, so each refusal costs one step and apply_batch stays within its existing `steps <= 2*len(ops) + 2*len(balances) + 10` bound (one loop pass plus one call per group). It handles numbers of up to 25 digits, which covers every 64-bit value. A digit loop would have broken that step bound when ops hold large numbers.
- No contracts were weakened. apply_batch already had `io` in its effects.
- Checked with `call` on: the CHANGE example ([10,5,0],[1,2,4,2,1,7]) -> [11,0,4]; the SPEC example -> [2,3]; edge cases (i64 min/max, equal accounts, amount 0, fee not covered) -> all refused with the right balances. A temporary main (since deleted) showed the output lines, e.g. `REFUSED 2 1 7` and `REFUSED -9223372036854775808 1 9223372036854775807`.
- The yor tools wrote solution.ledger.json and solution.done.json in this folder.
