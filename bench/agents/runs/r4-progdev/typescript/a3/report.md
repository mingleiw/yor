TASK p05 STATUS: DONE
TASK p06 STATUS: DONE
BUGS_CAUGHT: 1
p06, own deep-recursion stress test (t2.js run under node): the first evaluator was recursive in JS and overflowed the host stack (RangeError) on a legal program (99 nested lambda calls, each with 45 nested `+` at the call site, 326 chars). Rewrote it as an explicit-stack evaluator with no JS recursion; the same program now returns 4455, and the 100-call depth limit (error 7) still triggers exactly at the 101st nested call.
