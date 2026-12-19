TASK x01 STATUS: DONE
TASK x02 STATUS: DONE
TASK x03 STATUS: DONE
TASK x04 STATUS: DONE
BUGS_CAUGHT: 0

Notes:
- Every function is a `tested fn` with no `requires`, so any input the spec allows is accepted. Each one's `ensures` only states bounds (the range of the result, and the shape of the result array) that hold on every input. `yorc check` gives TESTED for all of them, and `yorc done --allow-tested` prints DONE for each file.
- I also checked each function with my own differential harness (scratch/t0*.py). It runs the yor interpreter with contracts checked and default fuel, and compares the output against an independent Python reference:
  - x01: about 70k cases (all 1- and 2-byte prefixes, every boundary code point, truncated encodings, random byte strings), compared with Python's strict UTF-8 decoder.
  - x02: about 370k cases (all 3999 standard numerals, each with every one-character insertion and deletion, plus random strings).
  - x03: about 30k cases (random expressions plus mutated ones, overflow edges, 30-deep parentheses, a 119-long unary-minus chain), compared with a recursive-descent tree evaluator.
  - x04: about 70k cases.
  There were no mismatches.
- x03 design: phase 1 is an iterative shunting-yard pass, so a syntax error is always found before any evaluation. Phase 2 evaluates the postfix code, whose order is exactly "left operand, then right operand, then the operator". There is no recursion, so the interpreter's 150-frame depth limit never applies.
- One reading I had to choose in x03: MIN % -1 returns [0, 0]. The spec defines a % b as a - b*(a/b), and I treated that as a definition, so only the result of % is range-checked, not the a/b inside it. MIN / -1 still reports overflow (code 3).
