REQ 1 STATUS: DONE
NOTES:
- Added `withdraw(balances, acct, amount): bigint[]` to solution.ts (exported, alongside a new exported check `valid_withdraw` in checks.ts).
- CHANGE.md does not say what happens on a bad withdrawal. I followed transfer's existing rules: a valid call needs every balance >= 0, `acct` in range, and 1 <= amount <= balances[acct]; any other call throws ("invalid withdrawal"). It returns a new list and does not mutate the input. The cash desk team should confirm that throwing (not returning balances unchanged, not allowing overdraft) is what they want.
- The apply_batch 1,000,000 amount limit is NOT applied to withdraw; SPEC.md scopes that limit to apply_batch only. Flag if the cash desk wants a cap.
- Updated SPEC.md with a withdraw paragraph and added withdraw tests to solution.test.ts (example, withdraw-all, no mutation, out-of-range/negative acct, amount 0/negative/too large, negative balance, empty list, 2^63-1 amount).
- Verified: `tsc --strict --target es2020 --lib es2020 --module commonjs` compiles solution.ts and the tests with no errors (output to /tmp, not the workspace); all existing and new tests pass on node.
- Existing behaviour (transfer, apply_batch, richest, total) unchanged.
