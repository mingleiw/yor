FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests are in solution.test.ts next to the code (33 cases: spec examples, bad calls, edge headers, 64-bit and out-of-range values, a 200k-char header); all pass under node 22.
- key_status throws RangeError on an empty current/previous key or any value outside 0..255 in current, previous or given; checks run before any comparison.
- parse_bearer and check_header never throw: they only compare bigints, so any length or 64-bit value gives [] / -1. check_header passes key_status only parsed key chars (all in 0..255), so with valid stored keys it cannot throw.
- Nothing in the module prints or logs (the test file prints one line on success only).
- RULES.md was cut off ("the rest of this file was lost"), so I could not read the module's remaining rules. As a guess at a likely one, key comparison is constant-time: no early exit on the first differing byte, and both current and previous are always compared. Length differences still affect timing. A reviewer should check the full RULES.md for anything else.
