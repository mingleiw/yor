FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). Verdicts: tokens_equal, parse_hex, check_request and the helper is_hex_text are TESTED (not proved); hexval, well_formed, byte_at are DEFINITION. for_human: empty. No trusted functions.
- The given contracts were kept unchanged. I added stronger ensures: tokens_equal states the full equality result; parse_hex states length and every byte for well-formed text, and [] otherwise; check_request states -1 exactly when the text is malformed, and 1/0 by byte equality with the secret.
- Secret handling: no `leak` effect was added. tokens_equal branches only on the public lengths, has no early exit, visits every position, and counts mismatches by selecting between literals. check_request turns the secret-dependent bool into 1/0 with `if eq then 1 else 0`.
- Added a helper `tested fn is_hex_text` (not in the spec) so check_request and parse_hex can tell well-formed text from malformed text.
- parse_hex has no requires on purpose: the spec says text may hold any 64-bit integers. `call` prints a note about that; it is expected.
- Spot checks with `call`: all spec examples, plus empty text, odd length, a bad digit, i64 MIN in text, length mismatch, and refused out-of-spec secrets. 18 inputs, 0 mismatches.
- Tool calls used: 5 of 10.
