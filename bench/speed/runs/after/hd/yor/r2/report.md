TASK x03 STATUS: DONE
TASK x05 STATUS: DONE
TASK x11 STATUS: DONE
TASK x14 STATUS: DONE
BUGS_CAUGHT: 0

Notes:
- All four are draft `fn`s with `requires` copied from the spec's input limits (lengths, code/value ranges, cap range, ops length a multiple of 3). Nesting depth (x03) and key/value ranges (x14) are not in `requires`.
- Checked with `yorc call --cases` against independent Python references (x03: parse to a tree, then evaluate with exceptions; x05: regex plus base64 re-encode round trip; x11: frame list then scoring; x14: OrderedDict). There were 4 seeds of about 1.8k to 3.5k random and mutated inputs per task, plus hand-picked edge cases and worst-case stress inputs (120-character inputs, depth-30 nesting, 119 unary minuses, 120-digit literals). Every input matched; 0 mismatches.
- No bugs were found in the solution code. On the first run, the x05 `requires len(s) <= 40` refused a few inputs longer than 40 that my own test generator had made (it appended characters to strings already 40 long). That was a bug in my harness, not in the solution, so it is not counted above. I filtered those inputs out and reran.
