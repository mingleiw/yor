TASK p05 STATUS: DONE
TASK p06 STATUS: DONE
BUGS_CAUGHT: 1
p06, own stress test (lambda body nested ~135 levels, recursed toward the 100-call limit) run under node: the recursive evaluator threw "Maximum call stack size exceeded" (JS RangeError) instead of returning error 7; rewrote the evaluator as an explicit-stack machine with no JS recursion.
