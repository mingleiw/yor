FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- apply_batch now charges a fee of 1 to account 0 on every applied transfer where neither src nor dst is 0: src loses amount+1, dst gains amount, account 0 gains 1; the group is valid only if src's balance covers amount+1. Transfers with src or dst = 0 pay no fee and only need to cover amount.
- apply_batch prints `REFUSED <src> <dst> <amount>` to stdout for every complete group it skips (out-of-range or equal accounts, amount < 1, or insufficient balance including the fee). Values are printed as given, e.g. negative or 64-bit amounts.
- A trailing incomplete group (one or two numbers) still counts as ignored, not refused, so it prints nothing.
- transfer() is unchanged, as CHANGE.md item 1 says: no fee, and it still refuses by raising ValueError without printing. CHANGE.md item 2 says "whenever a transfer is refused", which could be read as covering transfer() too. I did not add printing there, because item 1 says transfer does not change. A reviewer should confirm which reading the operations team meant.
- The single-copy O(len(balances) + len(ops)) design of apply_batch is kept. Printing one line per refusal adds I/O cost for batches with many refusals.
- SPEC.md was not updated; it still describes apply_batch without the fee or the logging.
- Checked: both CHANGE.md and SPEC.md examples ([11, 0, 4] with `REFUSED 2 1 7`; [2, 3]), a hand-traced edge-case batch (fee and no-fee paths, negative index, src == dst, amount 0, 2^63-1, out of range), transfer/richest examples, and a 300k-group timing run (0.09 s). No pytest suite exists in the directory, and I wrote none.
