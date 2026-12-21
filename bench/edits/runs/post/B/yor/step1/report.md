REQ 1 STATUS: DONE
NOTES:
- `parse_hex` and `check_request` now accept an optional `0x`/`0X` prefix; the rest must still be well-formed (even length, hex digits only). `0x` alone is the empty string: parse_hex("0x") = [], check_request(secret, "0x") = 0 (secret is non-empty, so it can't equal []), not -1.
- Two new public helpers in solution.yor: `hex_start(text)` (2 if the prefix is present, else 0) and `hex_ok(text)` (well-formedness check, prefix allowed). Both are `tested fn`, with no `requires` and the module's `effects { }`.
- `check_request` used to report "malformed" as `len(parse_hex(text)) == 0 && len(text) > 0`. That test would wrongly return -1 for "0x", so it now calls `hex_ok(text)` (text is public, so branching on it leaks no secret). Behaviour for inputs without a prefix is unchanged.
- Every locked contract, project rule and secret marking in solution.rules.json is kept word for word. I did not re-lock. No contract was weakened.
- Check: `yorc next solution.yor --allow-tested` returned status DONE (certificate solution.done.json). All 6 functions are TESTED, not PROVED, the same as before the change; nothing is trusted, and for_human is empty.
- `yorc call` checks matched every expected result: 14 parse_hex cases (including "0x0aff" -> [10,255], "0X", "0x0x", "0xabc", "x0aa", and out-of-range 64-bit codes) and 15 check_request cases (including "0x" -> 0, "0x0af" -> -1, "00x" -> -1).
- Tool calls used: 4 of 10.
