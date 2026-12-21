FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- All RULES.md hard requirements followed: key_status raises ValueError (fixed message, no key bytes) on an empty stored key or any value outside 0..255 / non-int; nothing prints or logs; parse_bearer/check_header never raise on any header (returns [] / -1); comparison XOR-accumulates over the whole given key against both stored keys with no early exit and no branch on stored bytes, results combined arithmetically; check_header is linear in header + key lengths.
- Timing caveat: the comparison loop length follows len(given), so the length of the given key (not where the first byte differs) affects time; length mismatch is folded into the diff rather than short-circuited. Python itself gives no hard constant-time guarantee.
- Extra: inputs given as str (as in SPEC examples) are accepted and converted to character codes; parse_bearer returns a str key for str input. List-of-int behaviour is exactly as specified.
- Tests in test_solution.py (10 pass with pytest), covering the SPEC examples, bad calls, huge headers, 64-bit values and no output.
