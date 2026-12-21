# Ledger

Account balances are a list indexed by account number.

**transfer(balances, src, dst, amount)**: returns a new list equal to `balances` except that `amount` has been
moved from account `src` to account `dst` (`src` loses it, `dst` gains it). A valid call has every balance
>= 0, `src` and `dst` in range and different, and 1 <= `amount` <= `balances[src]`.

**apply_batch(balances, ops)**: `ops` is read in groups of three numbers `(src, dst, amount)`; a trailing
incomplete group (one or two numbers) is ignored. Starting from `balances`, apply the groups in order: a group
that is a valid transfer on the balances at that moment is applied. The first group that is not (a bad
group) makes apply_batch raise `BadGroupError` (a `ValueError`) naming that group: its position (0-based group
index, i.e. `ops[3*position : 3*position+3]`), its three numbers (`src`, `dst`, `amount`, also as attributes) and
a reason; nothing is returned and `balances` is not modified. Otherwise return the final balances. Balances are >= 0; `ops` may hold any 64-bit integers.

**richest(balances)**: the index of the largest balance, the smallest such index on ties. `balances` has at
least one element.

Examples: transfer([5, 0], 0, 1, 3) = [2, 3]; apply_batch([5, 0], [0, 1, 3, 1, 0]) = [2, 3] (the trailing
`1, 0` is ignored); apply_batch([5, 0], [0, 1, 3, 0, 1, 9]) raises BadGroupError for position 1, (0, 1, 9)
(it asks for 9 but account 0 has 2);
richest([3, 7, 7]) = 1.

**total(balances)**: the sum of all balances (0 for an empty list). **richest** returns the largest index on ties (richest([3, 7, 7]) = 2).

**apply_batch** also treats any group whose amount is more than 1000000 as a bad group (raises).

**withdraw(balances, acct, amount)**: removes `amount` from account `acct` and returns the new balances.

**apply_one(balances, src, dst, amount)**: one group judged by apply_batch's rule (applied if valid, otherwise the balances unchanged; it never raises, unlike apply_batch); any 64-bit values may come in.
