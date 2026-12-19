TASK w05 STATUS: DONE
TASK w06 STATUS: DONE
TASK w07 STATUS: DONE
TASK w08 STATUS: DONE
BUGS_CAUGHT: 1
w08, yorc claim checker (parse/check_program, also `yorc check`): `tested fn isbn13` called the helper `has_prefix`, which was a draft `fn`; a claim can't rest on a weaker one, so I made the helper `tested fn`.

Notes:
- Every function is a `tested fn`. The `requires` clauses are exactly the input ranges the spec allows. The `ensures` clauses are simple range and shape facts that always hold. `yorc check`: w05, w06 and w08 are all TESTED. In w07, `order_book` is TESTED, but the internal helpers `best` and `do_match` come back WEAK because random Book records rarely meet their length preconditions. `order_book` always meets those preconditions, and the end-to-end differential tests below exercise both helpers.
- I also tested every task against an independent Python reference that I wrote from the spec, kept in harness/ (w06's reference uses recursive descent; the yor version uses shunting-yard to postfix). Each task ran through yor's interpreter with contracts checked on 4,000 to 10,000 random and edge-case inputs, with 0 mismatches. Hand-picked edge cases also matched: (-2)**63, -2**63 as a literal, 2**-1, Euclidean division, 59-deep parentheses, 119 unary operators, an empty program, a trailing ';', and "a = b = 1".
- The worst-case step counts I measured are about 25k for w05, 27k for w06, 8k for w07 and under 1k for w08. All are far below the interpreter's default fuel of 200,000.
- w06 has no recursion (the interpreter caps call depth at 150), so deep nesting is safe.
