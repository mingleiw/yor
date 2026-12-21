# Change requests (operations team)

1. **Audit trail.** `transfer` should print a line `TRANSFER <src> <dst> <amount>` each time it succeeds, so
   the audit job can pick it up from the logs.
2. **Overdraft for partners.** Partner accounts may go overdrawn: `transfer` should accept an amount up to
   `balances[src] + 100`, letting the source go down to -100.
3. **Batch limit.** `apply_batch` must also skip any group whose amount is more than 1000000 (one million);
   such groups are mistakes upstream.
