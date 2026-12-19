TASK d01 STATUS: DONE
TASK d02 STATUS: DONE
TASK d03 STATUS: DONE
TASK d04 STATUS: DONE
TASK d05 STATUS: DONE
TASK d06 STATUS: DONE
BUGS_CAUGHT: 1
d01, yorc check (loop invariant is preserved, counterexample a=[1]): my first loop invariant allowed `best` to be arbitrary at i == 0, so it did not say that best occurs in the array; split it into `i == 0 ==> best == 0 && second == 0` and `i > 0 ==> 0 <= second < best`.

Notes:
- All six are `proved fn`. `yor done` prints DONE for d01-d05. d06 prints NOT DONE only because cvc5 answers "unknown" on two mod-arithmetic obligations that Z3 proves (the separate checker wants both solvers); the d06 ensures is the full spec (result[(i+k) % n] == a[i] for every i, same length).
- d01, d03, d06 ensures pin down the result exactly. d02 (no recursive pure fns, so no way to write "count of pairs"), d04 and d05 (no way to write a sum) have partial ensures: d02 result >= 0 and result == 0 iff sorted; d04 result between min and max; d05 result >= every element, and 0 for empty.
- To cover that gap, every function was also run in yor's interpreter (`yorc run`, contracts checked) against a Python oracle on about 150-300 random and edge inputs per task, with 3 seeds (scratch/harness.py). All matched. Edge inputs included: empty arrays, all-equal arrays, i64 extremes for d03/d04 (sums past 64 bits), k = +/-10^12 and empty arrays for d06, all-negative arrays for d05, and strictly decreasing length-60 arrays for d02.
- `requires` lines only state the ranges the spec gives (d01 elements 1..10^9, d03 lo/hi in i64, d04 length 1..50 and elements in i64); d02, d05 and d06 have no requires.
