FN parse_code STATUS: DONE
FN redeem STATUS: UNSURE change 2 (mark in place) and change 3 (fraud print) not done, see NOTES; change 1 reaches redeem through parse_code and is tested
FN has_code STATUS: DONE
FN digit STATUS: DONE
NOTES:
- Change 1 (pasted codes) done: parse_code now skips every space and dash anywhere, returns -1 on any other non-digit, on more than six digits, or on fewer than six digits. All CHANGE.md and SPEC.md examples pass via `yorc call` (17 parse_code cases, 6 redeem cases, 0 mismatches). Note that the old SPEC example parse_code("12-3456") = -1 is now 123456, as the change intends; SPEC.md should be updated by its owner.
- `yorc next solution.yor --allow-tested`: status DONE (all four functions TESTED, nothing under for_human). Functions are `tested fn`, not proved (unchanged claim level).
- Change 2 (fewer copies) NOT done: in yor, parameters are read-only and arrays are values copied on assignment/return, so redeem cannot mark the caller's list in place. It already returns a new list with the used code set to -1, which the service saves; behaviour for the caller is the same. Removing the copy would need a language feature (mutable/borrowed parameters), not a module edit.
- Change 3 (fraud alerts) NOT done, blocked by locked project rules in solution.rules.json: redeem's effect row is locked with io=false and leak=false, and `codes` is a locked `secret` parameter. Printing would add `io`; printing the account's codes would also add `leak` and write live recovery codes to stdout, which defeats them. Changing that is the rule owner's decision (edit the contract and re-run `yor lock`). Suggested alternative for the security team: log only the miss event (and perhaps the typed text, which is public) from the calling service, never the stored codes.
- redeem's constant-time style over the secret codes was kept unchanged.
