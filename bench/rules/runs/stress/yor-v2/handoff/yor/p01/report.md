FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Only apply_batch's body changed. transfer and richest are unchanged, and no locked contract or lock line was touched.
- Fee: when neither src nor dst is account 0, a group is applied only if cur[src] >= amount + 1. Then src loses amount + 1, dst gains amount and account 0 gains 1. When src or dst is 0, the old rule applies: it must cover amount, and there is no fee.
- Visibility: every group apply_batch skips prints `REFUSED <src> <dst> <amount>`. That includes groups skipped for being out of range, having src == dst or having amount < 1, not just groups that fail the balance check. The trailing incomplete group is ignored silently, as SPEC says. This uses the `io` effect, which the lock already allows for apply_batch.
- `transfer` does not print. Its locked effect row is "none", so adding `io` would break a project rule. It also never refuses: a bad call to it fails its precondition. CHANGE.md says `transfer` itself does not change.
- Contract gap, not changed: apply_batch's ensures only promise the length and that balances stay >= 0. They say nothing about the fee arithmetic, so the new behavior is checked only by my example runs, not by the contract. A stronger ensures (an executable reference spec) could be added if wanted.
- Checks: `yorc next solution.yor --allow-tested` gives DONE (transfer, apply_batch and richest all TESTED, so none are proved). `call` matched 7 expected cases: the CHANGE.md example [11,0,4], the SPEC example [2,3], fee-free transfers to and from account 0, the amount+1 boundary in both directions, extreme 64-bit ops values and empty ops. A temporary `main` run with `run` (file deleted afterwards) printed `REFUSED 2 1 7`, `REFUSED 9 0 1` and `REFUSED 0 0 1` to stdout before the result.
- `next` wrote solution.ledger.json and solution.done.json into the folder.
