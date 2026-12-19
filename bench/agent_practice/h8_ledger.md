# ledger
Write two functions:
1. `proved fn apply(balance: int, op: int) -> int`: callers guarantee balance >= 0. A positive op is a deposit
   (add it); a negative op is a withdrawal of -op, applied only if it doesn't make the balance negative,
   otherwise ignored; op == 0 changes nothing.
2. `proved fn run(ops: [int]) -> int`: start from balance 0 and apply every op in order with `apply`.
   Return the final balance. Its ensures must pin the result down exactly (in terms of the ops), and
   the result is never negative.
