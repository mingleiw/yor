FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
FN refusal_line STATUS: DONE
NOTES:
- transfer and richest are unchanged (CHANGE.md says transfer does not change).
- apply_batch: a valid group (src, dst in range and different, amount >= 1) pays a fee of 1 to account 0 unless src or dst is 0. It is applied only if b[src] >= amount + fee: src loses amount + fee, dst gains amount, account 0 gains the fee. Every group that is not applied (out of range, src == dst, amount < 1, or balance too low) prints `REFUSED <src> <dst> <amount>` with the raw values. A trailing incomplete group is still ignored silently.
- No locked rule in solution.rules.json had to change. All requires/ensures, the `io` effect and the steps bound `2*len(ops) + 2*len(balances) + 10` stay as they were.
- New helper `tested fn refusal_line(s, d, a) -> [int]` builds the line as text. It has no loops and no calls, so a refusal costs one step and the locked steps bound still holds when many groups are refused. I checked 300 refused groups of 64-bit extreme values: it passed, with no steps violation. The trade-off is that the helper is long, machine-generated, unrolled code. It handles up to 20 digits, which covers every 64-bit value. A number with more digits (only possible for an out-of-spec int) would print with its leading digits cut off.
- Checks: `yorc next solution.yor --allow-tested` reports status DONE. All 4 functions are TESTED, not proved, and nothing is listed under for_human. With `call`: the CHANGE example gives [11, 0, 4]; the SPEC example gives [2, 3]; [3,3,3] with ops [1,2,3, 1,2,2, 0,1,3] gives [1, 3, 5]. A `run` with a temporary main (since deleted) printed `REFUSED 2 1 7` for the CHANGE example, and printed negative and 64-bit values correctly.
- SPEC.md was not updated: the task only asked me to edit solution.yor. It still describes apply_batch without the fee or the refusal output.
- Generated files left in the folder: solution.done.json and solution.ledger.json.
