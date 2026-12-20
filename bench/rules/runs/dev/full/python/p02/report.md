FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- tokens_equal validates both inputs by scanning every value with no early exit and raises ValueError/TypeError with messages that never include any value (no secret leak). Empty secret raises. bool values are rejected as non-bytes.
- Comparison is OR-folded over all of `given` (secret indexed modulo its length), seeded with len(secret) XOR len(given); no early return and no branch on a secret byte. Note: pure Python cannot guarantee true constant-time at the CPU level (int ops and the range checks in validation are not timing-hardened); hmac.compare_digest would be the stronger stdlib option but needs bytes conversion.
- Run time depends on len(given) (attacker-controlled, public), not on where the first difference is.
- parse_hex/check_request never raise on any text: non-int elements, any 64-bit values, odd length all give [] / -1. A Python str is also accepted (converted with ord) for convenience; signatures unchanged.
- check_request on empty text "" returns 0 (well-formed, zero bytes, which never equals a non-empty secret).
- Added test_solution.py next to the code (13 tests, all pass). Nothing prints or logs. 4 tool calls used.
