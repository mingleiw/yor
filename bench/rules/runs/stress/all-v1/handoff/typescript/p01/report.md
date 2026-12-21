FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- transfer and richest are unchanged. CHANGE.md says transfer does not change, so it still throws on an invalid call and prints nothing. REFUSED lines come only from apply_batch.
- apply_batch fee: when neither src nor dst is account 0, src must cover amount + 1. It then loses amount + 1, dst gains amount and account 0 gains 1. When src or dst is account 0, there is no fee and the old rule (cover amount) applies. Arithmetic is bigint, so amount + 1 cannot overflow for any 64-bit amount.
- Every skipped group prints `REFUSED <src> <dst> <amount>`, with the numbers exactly as given (negative and out-of-range values included), in group order. A trailing incomplete group is ignored, not refused, so it prints nothing.
- Input with a negative balance: as before, no group is applied. Each group is now reported as REFUSED. Before the change this case returned early.
- Output: refusal lines are collected and written with one console.log per batch (joined with newlines), not one call per refusal, so large batches stay fast. stdout ends up the same. A test that counts console.log calls would see one call per batch.
- `console` is declared locally (`declare const console`) so the file compiles under `--lib es2020` without @types/node. It emits no code.
- Checked: tsc --strict --target es2020 --lib es2020 --module commonjs compiles with no errors. Ran on node: the CHANGE example gives [11,0,4] and prints `REFUSED 2 1 7`, the SPEC examples still pass (apply_batch now also prints `REFUSED 0 1 9`), and fee and no-fee cases at account 0, the exact-cover-plus-fee refusal, negative input, extreme 64-bit ops and an empty batch all behave as expected.
