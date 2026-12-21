FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Change made only in apply_batch (CHANGE.md). transfer and richest are unchanged ("transfer itself does not change").
- Fee: when neither src nor dst is account 0, a group is valid only if balances[src] >= amount + 1; it then takes amount + 1 from src, gives amount to dst and 1 to account 0. Transfers with src or dst = 0 pay no fee and only need to cover amount. Account 0 always exists when a fee is charged (src, dst distinct, in range and both non-zero means len >= 3).
- Visibility: every complete group that is not applied (out-of-range or equal accounts, amount < 1, or not enough balance incl. fee) prints `REFUSED <src> <dst> <amount>`. A trailing incomplete group is not a transfer, so it is ignored silently, as before.
- `apply_batch` already had `io` in its locked effect row and the steps bound (2*len(ops) + 2*len(balances) + 10) is unchanged and still met; no locked rule (PROJECT RULES header, lock line, requires/ensures/effects/claims) was edited or weakened, and no rule conflict came up.
- SPEC.md still describes the old behaviour (no fee, no printing); I did not edit it since the task only named solution.yor. It should be updated by its owner.
- Checks: `python3 -m yorc next solution.yor --allow-tested` -> status DONE (all three are `tested fn`, verdict TESTED, not proved). `call apply_batch --cases -` with 14 hand-written cases (CHANGE.md example [10,5,0]/[1,2,4,2,1,7] -> [11,0,4] printing `REFUSED 2 1 7`, no-fee to/from account 0, exact fee coverage, fee shortfall, out-of-range, amount 0, src == dst, trailing group, extreme 64-bit values, empty balances, a chained batch, and a negative balance refused by requires): 0 mismatches, printed lines checked with expect_printed.
- The locked ensures of apply_batch only promise length and non-negative balances; the fee/refusal behaviour is checked by the tests above, not by a contract.
