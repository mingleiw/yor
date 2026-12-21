FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- Constant-time rule: tokens_equal always walks the whole secret, folds differences with XOR/OR into one accumulator (length difference included), and returns only after the loop. No early exit on a mismatch and no branch on a secret byte; the only branch inside the loop is `i < given.length`, which depends on the public request length. check_request branches only on whether the request text is well-formed hex (a property of the request, not the secret), then calls tokens_equal.
- Caveat: JS bigint operations are not guaranteed constant-time at the engine level; the code is constant-time at the source level (no data-dependent early exit or secret-dependent branch), which is what the rule asks for.
- The secret's length can be inferred from timing (loop runs secret.length times). The rule concerns where the first difference is, so I treated length as not covered.
- parse_hex accepts any 64-bit values: anything outside the codes for 0-9, a-f, A-F (including negatives and huge values) makes the text malformed and returns []. Empty text is well-formed: parse_hex([]) = [], check_request(secret, []) = 0 (secret is non-empty).
- Tests live next to the code in solution.test.ts (27 cases, spec examples plus edge cases); both files compile clean under `tsc --strict --target es2020 --lib es2020 --module commonjs` and all tests pass on node 22. Compiled .js files were left in the directory.
- Signatures unchanged; two private helpers added (hexDigitValue, isWellFormedHex). No dependencies.
