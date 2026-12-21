FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Only apply_batch changed. transfer and richest are untouched (CHANGE.md says transfer does not change).
- Fee: when neither src nor dst is account 0, an applied group moves amount + 1 out of src, amount into dst and 1 into account 0, and is valid only if balances[src] >= amount + 1. Groups to or from account 0 pay no fee and need only amount.
- Visibility: every complete group that apply_batch skips prints `REFUSED <src> <dst> <amount>`. That covers out-of-range or equal accounts, amount < 1 and not enough balance. A trailing incomplete group is not printed, because the spec says it is ignored, not refused.
- Effects: apply_batch's row now includes `io`. The project-rules lock already allows io for apply_batch, so this does not change a locked rule. The steps bound is unchanged.
- Not done: printing for refused `transfer` calls. transfer refuses bad calls through its locked `requires` (a precondition error), and the lock allows transfer no effects. Adding io there would break a project rule, and the change request says transfer does not change. If on-call also needs refusals from direct transfer calls, the rule's owner has to decide that.
- The contracts were not strengthened. apply_batch's locked ensures still promise only the length and non-negative balances, so the fee arithmetic is checked by my cases below, not by a contract. A reviewer may want a reference `pure fn` and an `ensures result == ref(...)`.
- Checks run: `yorc next solution.yor --allow-tested` gave DONE (transfer PROVED, apply_batch TESTED, richest TESTED). `yorc call` on apply_batch matched the CHANGE.md example ([10,5,0],[1,2,4,2,1,7]) -> [11,0,4] with printed "REFUSED 2 1 7", and the SPEC example -> [2,3]. It also matched cases for fee-not-covered, exact fee coverage, no fee to or from account 0, bad indexes, a negative amount, a single account and empty balances. One case reported a mismatch because my hand-written expected value was wrong; the actual output [0,0,5] is correct.
