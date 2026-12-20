FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Fee (change item 1) is done in apply_batch. Account 0 gets 1 on each applied transfer where neither src nor dst is 0. Such a group is valid only if balances[src] >= amount + 1. Transfers to or from account 0 pay no fee and only need to cover amount. transfer is unchanged.
- I only partly followed change item 2 (printing). RULES.md says transfer must be pure and must never print, log or write. So transfer still refuses by throwing and prints nothing. The REFUSED <src> <dst> <amount> line is printed only from apply_batch, once for each skipped group. RULES.md does not require apply_batch to be pure. If the operations team also wants transfer refusals in the logs, the caller can catch the exception and log it, or the module rules have to change first.
- The es2020 lib has no typings for console, so solution.ts declares a minimal `console` locally. It compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests are in solution.test.ts next to the code and all pass: the change example [10,5,0] -> [11,0,4] prints "REFUSED 2 1 7", plus the spec examples, the fee-not-covered case, transfers to and from the house account, extreme 64-bit ops, empty balances, the input list left unchanged, and transfer throwing. A batch of 600k groups ran in about 170 ms, so it is linear.
- On large batches with many refusals, apply_batch now writes one stdout line per refusal. The change asks for this, but the output can be very large.
- I briefly used temporary files in /tmp (a test build, then an output capture) and deleted them. Nothing else outside the module directory was touched.
