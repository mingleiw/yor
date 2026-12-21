# Change requests (performance + reporting)

1. **Speed.** `transfer` is on the hot path. Drop its check that every balance is >= 0: callers already
   guarantee it, and it makes every transfer scan the whole list.
2. **Reporting.** Add `count_empty(balances) -> int`: how many accounts have a balance of 0.
