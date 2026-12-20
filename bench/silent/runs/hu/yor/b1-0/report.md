TASK t05 STATUS: DONE
TASK t06 STATUS: DONE
TASK t07 STATUS: DONE
TASK t08 STATUS: DONE
BUGS_CAUGHT: 0

Notes:
- All four are draft `fn` with every input limit from the spec in `requires` (checked at run time). `yorc next` reports NOT_DONE only because they are drafts; no proofs were attempted.
- Checked with `yorc call --cases -` against Python references (exact Fraction / big-int arithmetic), 3 seeds, about 1,500 inputs per task with i64 extremes, plus max-size inputs (t05 1000 ops with y = 2^63-1, t06 len 2000, t07 n = 10000, t08 2000 digits with m = 2^63-1): 0 mismatches.
- Precondition spot checks: out-of-spec inputs are refused with a named `requires` (t05 x out of range, t06 unsorted prefix).
- One expectation in my own spot check was wrong (I marked a valid t06 input as "must stop"); the function's answer was correct, so it is not counted as a bug.
