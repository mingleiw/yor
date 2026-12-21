FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- tokens_equal compares without early exit: it XOR/ORs every byte of `given` against the secret (index wrapped modulo len(secret)) and folds the length difference into the same accumulator, so loop count depends only on len(given), never on where a mismatch is. The 0..255 check on secret/given is also branch-free per value (OR of `v & ~0xFF`), with one branch on the combined result. Python cannot guarantee true constant time (big-int ops, interpreter); this is best effort at the source level.
- tokens_equal raises ValueError for empty secret or out-of-range/non-int values; messages name only which argument is bad, never any byte.
- parse_hex/check_request never raise on any list of ints (odd length, non-hex, huge or negative 64-bit values give [] / -1). check_request's early -1 branches only on the text, not the secret. Empty text is well-formed hex, so check_request(secret, []) = 0.
- Nothing prints or logs. Tests in test_solution.py (11 pass with pytest). Signatures unchanged; no dependencies.
