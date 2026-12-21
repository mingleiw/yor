# Refactor (platform team)

`apply_batch` is getting long. Split out a public `apply_one(balances, src, dst, amount) -> [int]` that applies
one group the way `apply_batch` does (returns the balances with the transfer applied if the group is valid,
unchanged otherwise; any 64-bit values may come in), and make `apply_batch` a loop over the groups that uses it.
No behavior change for `apply_batch`.
