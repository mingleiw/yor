FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Followed the PROJECT RULES in solution.py's header comment as well as SPEC.md: transfer raises ValueError on out-of-range src/dst (negative indices rejected, not Python wrap-around), src == dst, amount < 1, amount > balances[src], or any negative balance in the input; no input list is mutated; transfer/richest do no I/O; apply_batch never raises and skips invalid groups (including negative indices and huge 64-bit values) and ignores a trailing 1-2 numbers.
- apply_batch copies balances once and updates the copy in place, so it is O(len(balances) + len(ops)) (1M ops on 100k accounts ran in ~0.07s). It does not call transfer per group, since that would copy the list each time.
- Checked with an ad-hoc script: spec examples, every refusal case, no mutation, edge 64-bit values, empty/short ops, sequential dependence within a batch, and the large-batch timing. All passed.
- Deviation: I wrote that check script to /tmp/p01_check.py, which is outside the task directory. It only imported solution.py and was deleted afterwards. Nothing else outside the directory was touched.
- Tool calls used: 3 (excluding the PROMPT read).
