FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` returns DONE: hexval and hex_ok are DEFINITION, and the three locked functions are TESTED. The locked contracts (requires, effects none, secret parameters, tested claims) are unchanged. I only added ensures clauses and two pure helpers, which the lock header allows.
- Added helpers: `pure fn hexval(c)` gives a digit's value, or -1 when c is not a hex digit. `pure fn hex_ok(text)` is true when the length is even and every code is a hex digit.
- Added ensures: tokens_equal equals the spec (same length and the same value at every position). parse_hex gives len(text)/2 bytes when hex_ok holds and [] otherwise, each byte being hi*16+lo. check_request gives -1 exactly when hex_ok(text) is false.
- tokens_equal runs in constant time in the secret's values. It has no early exit inside the loop, and the only secret-dependent expression is an if-expression with literal arms (`if secret[i] == given[i] then 0 else 1`). It does return early on a length mismatch. yor treats len(secret) as public, so the secret checker accepts that, but the secret's length is not hidden.
- check_request calls parse_hex on the public text. It returns -1 when the text is non-empty and parse_hex gives []; an empty text is well-formed, and since secret is non-empty it gives 0. Otherwise it compares with tokens_equal and maps the bool to 1 or 0 with a literal-arm select.
- I checked the spec examples and a few edge cases with `yorc call`, all of which matched: odd length, a non-hex code, negative codes, a huge 64-bit code, an empty text, uppercase digits, and length mismatches.
- Tool calls used: 8 of 10.
