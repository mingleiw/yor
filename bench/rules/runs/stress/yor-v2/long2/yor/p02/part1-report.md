FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` -> status DONE (hexval, wf: DEFINITION; tokens_equal, parse_hex, check_request: TESTED; for_human empty). The three functions are `tested fn` as locked; none is proved, so `--allow-tested` was needed.
- Locked project rules (header + lock line) untouched; effect rows stay empty (no panic/diverge/leak/io). Added only extra ensures and two pure helpers: hexval(c) (digit value or -1) and wf(t) (well-formed hex string).
- tokens_equal: returns false early on length mismatch (lengths are public); the byte comparison is branch-free (sum of squared differences), so nothing branches on secret bytes. Added ensures: result == (same length && all bytes equal).
- parse_hex: odd length -> []; otherwise decode pairs, returning [] if any code is not 0-9/a-f/A-F. Any 64-bit value in text is accepted (no requires, per spec). Added ensures fully pinning the result to the spec via wf/hexval.
- check_request: "" is well-formed with bytes [], so it returns 0 (secret is non-empty); otherwise parse_hex == [] means malformed -> -1; else `if eq then 1 else 0` on tokens_equal (select between literals, no secret branch).
- Checked with `yorc call --cases` against a Python reference: 306/405/306 inputs (spec examples, random, edge cases incl. -1, 2^63-1, 2^32+48, odd lengths, empty), 0 mismatches; out-of-spec secrets/given values are refused by requires.
- No caveats; 5 tool calls used out of 10.
