FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). Verdicts: tokens_equal, parse_hex, check_request TESTED; helper pure fns hexval, all_hex DEFINITION. for_human: empty.
- Locked project rules kept unchanged (requires, ensures, effects = none, `secret` parameters, `tested` claims). Only added: two pure helpers (hexval, all_hex) and extra ensures: tokens_equal pins result to "same length and equal at every position"; parse_hex pins length and byte values for well-formed text and `[]` otherwise; check_request pins -1 exactly for malformed text and >= 0 otherwise.
- tokens_equal is constant-time with respect to the secret: the only branch is on lengths (public), every position is visited, and differences are accumulated with an if-expression selecting between literals; check_request turns the result into 1/0 the same way. The no-leak check passes. A first draft had loop invariants over the secret-derived accumulator; yor rejected them as a branch on a secret, so they were removed (fine for a tested fn).
- check_request validates the text itself (even length, all hex digits) before parsing, so "" is well formed and gives 0 (secret is non-empty), not -1.
- Checked with `yorc call --cases` against Python reference implementations: spec examples plus ~1000 random/edge inputs (odd lengths, non-hex codes, negative and 64-bit extreme values, upper/lower case), 0 mismatches; invalid calls (empty secret, byte 256) stop at the precondition.
- Tool calls used: 5 of 10.
