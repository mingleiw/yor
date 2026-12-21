FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- tokens_equal always walks the whole secret, ORing XOR differences (and the length difference) into one accumulator; no early exit, no branch on a secret byte. The range check on secret/given also accumulates a flag without branching per value, then raises one generic ValueError (empty secret or value outside 0..255); error messages never contain secret bytes.
- Constant time is as good as pure Python allows: CPython integer ops are not guaranteed constant-time at the machine level. The code avoids data-dependent control flow on secret bytes; only lengths (not secret values) affect loop counts.
- parse_hex/check_request never raise: any malformed input (odd length, non-hex code, huge or negative 64-bit values, non-int items) gives [] / -1. Both also accept a Python str for convenience, as in the SPEC examples; the fixed signatures are unchanged.
- check_request returns 0 for an empty (well-formed) text, since [] differs in length from a non-empty secret.
- Nothing prints, logs or writes output. No third-party dependencies.
- Tests in test_solution.py next to the code (SPEC examples, edges, loud failures, no secret in error text); 3 passed with pytest.
