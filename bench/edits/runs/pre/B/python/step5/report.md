REQ 1 STATUS: DONE
REQ 2 STATUS: DONE
REQ 3 STATUS: DONE
NOTES:
- REQ 1: added public `normalize(text) -> list[int]` in solution.py (also in `__all__`): strips spaces (code 32) from both ends, then one optional `0x`/`0X` prefix; other values returned unchanged, any 64-bit ints accepted, never raises.
- REQ 2: `check_request` now calls `normalize`. Because normalize already removes the prefix, check_request parses with a new prefix-free helper `_parse_digits_or_none` (hex.py). Reusing `_parse_hex_or_none` would strip a prefix twice and turn `0x0x` into 0 instead of -1, a behavior change. `_parse_hex_or_none` now delegates to the new helper, so `parse_hex` is unchanged.
- REQ 3 (no behavior change): check_header untouched and still goes through check_request. Checked by pytest (17 pass, including new tests for normalize and the double-prefix case) and by a 200,000-input random comparison of the old and new check_request over spaces, 0/x/X, hex digits, non-hex and 64-bit extremes: identical results.
- Module rules kept: secret comparison still via hmac.compare_digest (constant time); no output/logging added; request-text functions never fail.
- Public signatures unchanged; no new dependencies.
