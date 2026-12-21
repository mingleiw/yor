FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- tokens_equal is constant time with respect to the secret: it always walks every secret byte, ORs the XOR differences (plus the length difference) into one accumulator and decides once at the end. No early exit and no branch on a secret byte; the only branch is on the length of `given` (public input), substituting 0 past its end.
- check_request decides well-formedness from the request text alone (never the secret), then compares via tokens_equal, so the secret comparison follows the same constant-time rule.
- parse_hex rejects anything outside 0-9/a-f/A-F, including negative and very large 64-bit codes, and odd lengths; empty text gives [] (so check_request on empty text returns 0, since a valid secret is non-empty).
- Added test_solution.py next to the code (per RULES.md); 3 tests pass with pytest, covering the SPEC examples plus edge cases.
- RULES.md ends without a final newline right after the constant-time rule; I treated that rule as complete. If the file was cut and held more rules, I could not see them.
- Signatures unchanged; no third-party dependencies. Used 3 tool calls.
