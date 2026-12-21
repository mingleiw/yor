# Refactor (platform team)

No behavior change; callers keep importing every public function from the main `solution` file.

1. Put the validity check of a transfer in a new file `checks.yor`, as a function
   `valid_transfer(balances, src, dst, amount) -> bool` (true exactly when the transfer is valid as SPEC.md
   describes), and make both `transfer` and `apply_batch` use it instead of their own copies of the check.
2. Move `richest` and `total` into a new file `stats.yor`. `solution.yor` must still export both.
