FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- tokens_equal: always walks every secret position and folds length mismatch and byte differences into one accumulator (no early exit, no branch on secret bytes). Range validation is also branch-free per value (OR of `v >> 8`), with one check at the end. Error messages never contain any values. Raises ValueError on empty secret or any value outside 0..255.
- Python gives no real constant-time guarantee (big-int ops, interpreter); the code avoids data-dependent early exits and secret-byte branches, which is the best a pure-Python version can do. The only data-dependent branch in the loop is on the public length of `given`.
- check_request uses an internal parser returning None for malformed text, so empty text ("" is well-formed) returns 0, not -1. Parsed bytes are always 0..255, so the tokens_equal call cannot raise there.
- Nothing prints or logs.
- Instruction deviation: my ad-hoc check script was written to /tmp (outside the module directory), run once, then deleted. It covered the spec examples, empty/odd/non-hex text, 64-bit extreme values, length mismatches and every tokens_equal error case; all passed.
- Tool calls used: 3 of 10 (plus the free PROMPT read).
