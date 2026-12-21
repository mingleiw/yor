REQ 1 STATUS: DONE
NOTES:
- Added `withdraw(balances, acct, amount) -> list[int]` to solution.py and to `__all__`. It returns a new list; the input is not modified.
- CHANGE.md does not say what happens on a bad withdrawal. I followed `transfer`'s existing rules for the source account: a valid call has every balance >= 0, `acct` in range (negative indexes are rejected, not wrapped) and 1 <= `amount` <= balances[acct]. Anything else raises ValueError, as `transfer` does. So overdrafts, zero or negative amounts and an empty list are rejected. If the cash desk team wants something else (clamping, overdraft, a no-op on a bad call), this needs their decision.
- apply_batch's 1,000,000 cap is not applied to withdraw; CHANGE.md does not ask for it, and transfer is not capped either.
- SPEC.md was not updated (it describes today's module; I left it alone). The cash desk team may want a `withdraw` entry added there.
- Added test_withdraw to test_solution.py; all 7 tests pass (`python3 -m pytest -q`).
- Observation, not changed: the comment in solution.py says the batch cap came from "CHANGE.md request 3", but the current CHANGE.md has only this one request. The comment is stale.
