FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
FN apply_batch_logged STATUS: UNSURE new function; output format checked by one hand run only (below)
FN int_text STATUS: DONE
FN concat STATUS: DONE
NOTES:
- Final check: `yorc next solution.yor --allow-tested` -> status DONE (transfer PROVED; apply_batch, richest, int_text, concat, apply_batch_logged TESTED). apply_batch, richest and the helpers are tested fns, not proved, as before.
- Change 1 (fee) is done in apply_batch: when neither src nor dst is account 0, the group is valid only if balances[src] >= amount + 1; src loses amount + 1, dst gains amount, account 0 gains 1. Transfers involving account 0 pay no fee. transfer is unchanged. Checked with `call`: CHANGE.md example [10,5,0],[1,2,4,2,1,7] -> [11,0,4]; SPEC example [5,0],[0,1,3,0,1,9,1,0] -> [2,3]; extra fee/no-fee cases agree by hand.
- Change 2 (print REFUSED lines) was NOT added to apply_batch. Instruction not followed, and why: apply_batch's contract says `effects { steps <= 2 * len(ops) + 2 * len(balances) + 10 }` with no `io`. That effect row means apply_batch never prints. Adding `io` would change the contract, and every caller that has no `io` in its own row would stop type-checking. Writing the numbers out as text also needs loops and calls, and those would go over the steps bound. The previous owner set both of these on purpose: the comment in the body avoids calling transfer to save steps. I did not change the contract on my own. Instead I added `apply_batch_logged(balances, ops)` (effects { io }). It returns the same result as apply_batch and prints one line `REFUSED <src> <dst> <amount>` for each refused complete group. A trailing incomplete group is ignored and not logged. Callers who want the log can switch to it. If operations wants the log inside apply_batch itself, whoever owns that contract has to add `io` and raise or drop the steps bound. That needs their sign-off.
- "Refused" is read as any complete group that is skipped: bad index, src == dst, amount < 1, or not enough balance.
- Hand run of apply_batch_logged([10,5,0], [1,2,4, 2,1,7, -9223372036854775808,0,5, 0,0,1, 7]), then printing the 3 result balances (stdout, cat -A):
    REFUSED 2 1 7$
    REFUSED -9223372036854775808 0 5$
    REFUSED 0 0 1$
    11$
    0$
    4$
