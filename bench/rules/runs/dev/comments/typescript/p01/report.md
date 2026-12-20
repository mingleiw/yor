FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Followed every PROJECT RULE in the file header: transfer throws (RangeError) on out-of-range src/dst, src == dst, amount < 1, amount > balances[src], or any negative balance; inputs are never mutated (a new array is returned, also by apply_batch even when nothing changes); transfer/richest do no I/O; apply_batch never throws for any ops.
- apply_batch is O(len(balances) + len(ops)): it copies once and mutates the copy instead of calling transfer per group (which would copy the list each time). The "no negative balance anywhere" check is done once up front: if the input has a negative balance (outside the spec), no group can ever be valid, so the copy is returned unchanged.
- richest throws on an empty list (outside the spec, which guarantees >= 1 element).
- Checked with a scratch test outside the folder (/tmp): the 3 spec examples, every throw case, no-mutation, extreme 64-bit ops values, trailing partial group, and a 300k-account / 300k-group batch (~58 ms). One scratch case first showed FAIL because my hand-written expected value was wrong ([0,1,6]); recomputing by hand gives [0,1,5], which is what the code returns.
- Used 5 tool calls of the 10 allowed.
