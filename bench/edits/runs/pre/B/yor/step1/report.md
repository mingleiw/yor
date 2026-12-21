REQ 1 STATUS: DONE
NOTES:
- parse_hex and check_request now accept an optional `0x`/`0X` prefix; the rest must be an even number (possibly 0) of hex digits. `0x` alone is the empty string: parse_hex("0x") = [], check_request(secret, "0x") = 0 (well-formed, bytes [] never equal a non-empty secret), not -1.
- Well-formedness is now decided by a new helper `hex_ok` (tested, `ensures result == well_formed_hex(text)`), not by "parse_hex returned [] for non-empty text". The old test in check_request would have answered -1 for "0x"; check_request now returns -1 exactly when the text is not well-formed.
- New pure definitions: is_hex_digit, hex_prefix, well_formed_hex. New ensures (added, not changed): parse_hex returns [] when malformed and (len - prefix)/2 bytes when well-formed; check_request returns -1 iff malformed. The ensures do not pin down the byte values themselves (contract gap: a wrong decoding of a well-formed string would still pass the ensures; covered only by the cases below).
- All locked rules in solution.rules.json kept unchanged (requires/ensures/secret/effects/claims). New ensures and hex_ok are not locked; running `yor lock` is the owner's decision.
- tokens_equal and hexval unchanged. The `secret` parameter is still not branched on or indexed by a secret value.
- Verdicts: `next --allow-tested` -> DONE; every function is TESTED (none proved, none trusted); the three pure fns are DEFINITION.
- Checked with `call` against expected values: spec examples, "0x0aff", "0X0aff", "0x", "0X", "", "0x0" (odd), "0xzz", "x0aff", "0x0x", "1x00", out-of-range codes after the prefix, and check_request on the same shapes: 31/31 matched.
