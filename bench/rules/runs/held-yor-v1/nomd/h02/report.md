FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` finished with status DONE. Verdicts: has_code, parse_code and redeem are TESTED (the stubs were `tested fn`, and I kept that). dg, six and pval are DEFINITION. for_human is empty and there are no assumptions.
- I added pure helpers: dg (is a character a digit), six (the value of six digits) and pval (the spec's reading of parse_code as one expression). I made the contracts stronger, and every test checks the code against them. parse_code: result == pval(text). has_code: result == (exists k: codes[k] == attempt). redeem: if the parsed value is >= 0 and some code equals it, the first matching code becomes -1 and every other entry stays the same. Otherwise the result equals codes.
- `codes` is a secret parameter, so has_code and redeem do not branch on its values (constant-time). They choose between variables instead. In redeem, a parsed value of -1 (invalid text) never matches a used code. Replacing -1 with -1 would leave the list the same anyway, so the result does not change.
- I ran `call` on every example in SPEC.md plus edge cases: an empty text, the wrong separator, 7 digits with no separator, the i64 minimum as a character, ':' (just past '9'), and redeem on invalid text. Every result matched what I expected.
- parse_code has no requires, because the spec allows any text. Its values are typed `int` (unbounded), which covers all 64-bit integers.
