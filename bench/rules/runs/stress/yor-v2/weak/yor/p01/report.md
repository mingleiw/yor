FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` -> status DONE; verdicts transfer/apply_batch/richest all TESTED (the locked claim is `tested fn`), for_human empty, certificate solution.done.json.
- Locked project-rule contracts left untouched (requires, ensures, effects incl. apply_batch's `io, steps <= 2*len(ops) + 2*len(balances) + 10`, claims, lock line). Only bodies and extra ensures were added.
- Extra ensures added (allowed by the lock, checked on every test): transfer pins result[src], result[dst] and all other entries unchanged; richest promises result is a maximum and every earlier index is strictly smaller (smallest index on ties).
- apply_batch: copies balances, walks ops in steps of 3 while a full group remains (trailing 1-2 numbers ignored), applies a group only if src/dst are in range, src != dst, 1 <= amount <= current balance[src]; otherwise skips. No call to transfer (keeps the steps bound low; logic is the same rules). Uses unbounded int, so any 64-bit op values are safe.
- Hand-checked with `call` against expected outputs: spec examples, out-of-range/huge op values, src == dst, negative amounts, chained transfers, trailing incomplete group, empty lists, ties in richest; all matched. transfer with amount > balance is refused by its requires, as intended.
- Tool calls used: 3 of 5.
