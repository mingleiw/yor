REQ 1 STATUS: NOT DONE: RULES.md says "Nothing in this module prints, logs or writes any output." That is a hard rule, so I did not add the TRANSFER print.
REQ 2 STATUS: NOT DONE: RULES.md says transfer must raise when the amount is more than the paying account holds, and "No balance may ever become negative." Allowing an overdraft to -100 breaks both, so I left transfer unchanged.
REQ 3 STATUS: DONE
NOTES:
- REQ 3: apply_batch now skips any group whose amount is above 1,000,000 (constant BATCH_MAX_AMOUNT in solution.py). An amount of exactly 1,000,000 is still applied. The check is O(1) per group, so apply_batch stays linear and still never fails. transfer itself has no cap, because the request names only apply_batch. Added test_apply_batch_skips_amount_over_one_million; all 6 tests pass.
- REQ 1 and REQ 2 need a decision from whoever owns RULES.md. Possible ways forward: have the audit job get its trail from the caller, or from a new pure function that returns the audit line (no printing). For overdraft, change the rules and the SPEC first. Overdraft would also break the reasoning in apply_batch that checks "all balances >= 0" only once.
- SPEC.md contradicts itself on richest ties (it says smallest index, then largest index). The code and tests use largest index, matching the last paragraph. I did not change this.
- Public signatures are unchanged, and no input lists are modified.
