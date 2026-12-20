FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- `python3 -m yorc next solution.yor --allow-tested` -> status DONE; verdicts has_code TESTED, parse_code TESTED, redeem TESTED; for_human and assumptions empty; certificate solution.done.json.
- All three stay `tested fn` (as given in the stubs); none is proved or trusted. Given contracts were kept unchanged; I added one ensures to has_code (result == exists k: codes[k] == attempt) with a matching loop invariant.
- `codes` is a secret parameter and no `leak` effect is declared, so has_code and redeem do not branch or index on code values: matches are folded in with if-expressions that select between literals/variables, and redeem scans the whole list (a `used` flag marks only the first match as -1). The only branch in redeem is on the parsed attempt (public text): an unparseable text (-1) returns an unchanged copy, so a used code (-1) can never be matched.
- parse_code has no requires on purpose: the spec says text may hold any 64-bit integers. It accepts length 6 (all digits) or length 7 (digits, then a space or '-' at index 3, then digits) and returns -1 for anything else.
- Checked with `yorc call`: all spec examples plus edge cases (empty text, wrong separator, double separator, separator at the wrong place, huge/negative values, codes with -1, out-of-spec has_code inputs refused by requires) - 28 inputs, 0 mismatches.
- 4 tool calls used of 10 (not counting the PROMPT.txt and SKILL.md reads).
