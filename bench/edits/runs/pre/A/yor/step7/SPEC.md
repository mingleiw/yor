# Ledger

Account balances are a list indexed by account number.

**transfer(balances, src, dst, amount)**: returns a new list equal to `balances` except that `amount` has been
moved from account `src` to account `dst` (`src` loses it, `dst` gains it). A valid call has every balance
>= 0, `src` and `dst` in range and different, and 1 <= `amount` <= `balances[src]`.

**apply_batch(balances, ops)**: `ops` is read in groups of three numbers `(src, dst, amount)`; a trailing
incomplete group (one or two numbers) is ignored. Starting from `balances`, apply the groups in order: a group
that is a valid transfer on the balances at that moment is applied, any other group is skipped. Return the
final balances. Balances are >= 0; `ops` may hold any 64-bit integers.

**richest(balances)**: the index of the largest balance, the smallest such index on ties. `balances` has at
least one element.

Examples: transfer([5, 0], 0, 1, 3) = [2, 3]; apply_batch([5, 0], [0, 1, 3, 0, 1, 9, 1, 0]) = [2, 3]
(the second group asks for 9 but account 0 has 2, so it is skipped; the trailing `1, 0` is ignored);
richest([3, 7, 7]) = 1.

**total(balances)**: the sum of all balances (0 for an empty list). **richest** returns the largest index on ties (richest([3, 7, 7]) = 2).

**apply_batch** also skips any group whose amount is more than 1000000.

**withdraw(balances, acct, amount)**: removes `amount` from account `acct` and returns the new balances.

**apply_one(balances, src, dst, amount)**: one group as apply_batch applies it (applied if valid, otherwise the balances unchanged); any 64-bit values may come in.

**count_empty(balances)**: how many accounts have a balance of 0 (0 for an empty list). Balances are >= 0.
