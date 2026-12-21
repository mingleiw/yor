REQ 1 STATUS: NOT DONE partly: errors now name the argument; for a bad `given` value they give its position, the value and the whole `given` token. For `secret` they give neither position, value nor the token, because RULES.md forbids secret bytes in error messages.
REQ 2 STATUS: NOT DONE returning early would break the RULES.md rule that comparing against the secret takes the same time wherever the first difference is. Instead the byte loop now uses hmac.compare_digest (stdlib, constant-time, time depends only on len(given)), which is faster for long tokens without stopping early.
REQ 3 STATUS: DONE
NOTES:
- REQ 1 conflicts with the "never reveal the secret" rule: "include both tokens" and the position/value of a bad secret byte were left out on purpose. Support can still reproduce from the `given` token and the argument name. Error messages for `given` print the whole given list, which can be long.
- REQ 2 conflicts with the constant-time rule, so no early exit. Validation of `secret` still scans every value; finding the bad position in `given` stops early, which is fine as `given` is not secret.
- REQ 3: only spaces (code 32) before/after are stripped, in check_request only (parse_hex unchanged, as CHANGE.md asks only for check_request). Spaces inside the token, tabs etc. still give -1. Stripping happens before the optional 0x prefix, so " 0x0aff " = 1; all spaces = empty token = 0.
- Public signatures unchanged; hex.py unchanged. 14 tests pass (2 new tests added in test_solution.py).
