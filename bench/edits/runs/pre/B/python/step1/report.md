REQ 1 STATUS: DONE
NOTES:
- `parse_hex` and `check_request` now accept an optional `0x`/`0X` prefix; the rest must still be well-formed hex, and `0x` alone counts as the empty string (`parse_hex` gives `[]`, `check_request` compares it against the secret and gives 0, not -1).
- Fixed a bug that the prefix would have exposed: `check_request` used to decide "malformed" from `parse_hex` returning `[]` for non-empty text, which would wrongly give -1 for `0x`. Parsing now goes through a private helper that returns `None` for malformed text, and `parse_hex` maps that to `[]`.
- `tokens_equal`: byte-range checks on `secret`/`given` now scan every value without stopping at the first bad one, so the check does not branch early on a secret byte (RULES: constant time). Error messages still hold no secret bytes. Public signatures are unchanged.
- Added `test_solution.py` next to the code (spec examples, prefix cases, bad calls, huge 64-bit values); `python3 -m pytest` gives 12 passed.
- Limit: Python gives no hard constant-time guarantee (big-int ops, interpreter); the code avoids early exits and data-dependent branches on secret bytes at the source level.
