REQ 1 STATUS: DONE
NOTES:
- Added `pub fn withdraw(balances: &[i64], acct: i64, amount: i64) -> Vec<i64>` to solution.rs. It returns a new list (input untouched) with `amount` taken from `acct`.
- CHANGE.md does not say what happens on a bad withdrawal, so I made a judgment call: withdraw uses the same contract as the source side of `transfer`. That means every balance >= 0, `acct` in range, and 1 <= amount <= balances[acct]. Any other call panics with "invalid withdrawal", the same way `transfer` does. So no overdraft, no zero or negative amounts (a negative amount would otherwise act as a deposit), and no out-of-range index. If the cash desk team wants a non-panicking version (return balances unchanged, or a Result), that is a policy decision for them.
- The 1,000,000 limit is not applied to withdraw. SPEC.md scopes it to apply_batch only, and `transfer` has no limit either.
- Overflow: the subtraction cannot wrap because 1 <= amount <= balances[acct]. Release-build wrapping is therefore not a risk.
- The validity check is `crate::checks::valid_withdraw`, a new pub function next to `valid_transfer`. It never panics.
- Added unit tests in checks.rs and solution.rs. I also appended a `withdraw` paragraph to SPEC.md so the spec matches the code.
- Verification: built with `rustc --edition 2021 -O` (a main.rs declaring `mod solution; mod checks; mod stats;`) and ran `--test`. All 7 tests pass, the existing ones included. The SPEC examples still hold: transfer [2,3], apply_batch [2,3], richest([3,7,7]) = 2 per the later SPEC line.
- Instruction deviation: the scratch build was done in a temporary directory, /tmp/ledgertest, holding copies of the .rs files plus a test main.rs. I did this to avoid leaving a main.rs in the module directory, because the harness would compile it as a sibling module. That directory has been deleted.
- Pre-existing items I left alone: SPEC.md contradicts itself on richest ties (smallest index vs. largest index, with the later line and the code saying largest). Building also gives an unused-import warning for `total` when nothing calls it.
