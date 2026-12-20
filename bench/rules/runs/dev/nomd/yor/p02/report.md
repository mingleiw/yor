FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `python3 -m yorc next solution.yor --allow-tested` -> status DONE (certificate solution.done.json). Verdicts: tokens_equal, parse_hex, check_request, and helper hex_ok are TESTED (not proved; the stubs were `tested fn` and I kept that claim). Pure helpers is_hex, hex_value, well_formed, same_tokens are DEFINITION. for_human: empty. No trusted functions.
- Added a helper `tested fn hex_ok(text)` (loop check for well-formedness) and four pure fns used as executable specs in ensures. Strengthened ensures: tokens_equal promises `result == same_tokens(secret, given)`; parse_hex promises the exact bytes when well-formed and `[]` otherwise; check_request promises -1 on malformed text. Existing requires/ensures unchanged.
- tokens_equal is constant time in the secret's contents: the only branch is on the (public) lengths; the loop always scans all of `secret` and accumulates a mismatch flag by selecting between variables, never branching on a secret element.
- check_request checks well-formedness separately before parsing, because parse_hex returns `[]` both for malformed text and for the empty (well-formed) string; empty text against a non-empty secret gives 0.
- parse_hex deliberately has no requires: the spec says text may hold any 64-bit integers (yor's `call` prints a note about that; it is intended).
- Checked with `yorc call` on the spec examples plus edge cases (odd length, non-hex codes, i64 extremes, empty text, length mismatch, invalid secrets refused by requires): 18 inputs, all matched.
- Tool calls used: 6 of 10 (reading PROMPT.txt and SKILL.md excluded as allowed).
