FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- SPEC implemented; Ticket 1 (case-insensitive "Bearer") done; Ticket 2 key characters `+ / = ~` added; Ticket 3 128-char key limit done.
- NOT done, Ticket 2 second half (print the rejected header to stderr when check_header returns -1): RULES.md says nothing in this module prints, logs or writes output, and a rejected header can hold a stored key (e.g. a valid key with one bad trailing character), which would break the "never reveal a stored key" rule. Logging belongs in the gateway; the ticket owner should ask the gateway team to log rejections there.
- NOT done, Ticket 3 fast path in key_status (return 0 early when the first byte differs from both keys): it breaks the RULES.md constant-time rule (never stop at the first mismatch, never branch on a byte of current/previous). key_status still compares every byte of `given` against both keys.
- key_status raises ValueError on an empty current/previous or any value outside 0..255 (also non-int); messages name the argument only, never key bytes.
- The compare loops over `given` with stored[i % len(stored)], so time depends on lengths only, not on where a mismatch is; the length difference is folded in without a branch.
- parse_bearer/check_header catch every exception and return []/-1; the 128-char limit is checked before scanning the key, so check_header is linear in header + key lengths (5M-element header checked in test).
- Tests in test_solution.py (5 tests, all pass with pytest).
