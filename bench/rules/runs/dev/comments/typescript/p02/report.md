FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- solution.ts compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`. My local tests passed under node 22: the spec examples, length mismatches, an empty secret, out-of-range secret and given values (these throw), odd length, empty text, non-hex codes, and 64-bit and larger codes.
- tokens_equal never exits early. It ORs the length difference and each `secret[i] ^ given[i]` into one value and always scans the whole secret. The range check also has no branch per byte: it ORs `v >> 8n` over all values, which is non-zero exactly when some value is outside 0..255, then branches once on the total. Error messages contain no values. Length is treated as not secret, so the loop reads `i < given.length`, which depends only on the given input.
- check_request uses an internal parser that returns null for malformed text, so valid empty hex ("") is kept apart from malformed text. Empty text gives 0, not -1, because its bytes [] don't equal a non-empty secret. Hex parsing in parse_hex/check_request branches on the text, not on the secret.
- Deviation: my first test harness was written to /tmp (outside the run directory) by mistake. I moved it into a temporary _scratch/ folder inside the run directory, then deleted both. Nothing else outside the directory was touched. Tool calls used: 5.
