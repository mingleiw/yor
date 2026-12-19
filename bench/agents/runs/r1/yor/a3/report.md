TASK d13 STATUS: DONE
TASK d14 STATUS: DONE
TASK d15 STATUS: DONE
TASK d16 STATUS: DONE
TASK d17 STATUS: DONE
TASK d18 STATUS: DONE
BUGS_CAUGHT: 1
d16, yorc check (proof of a loop invariant failed, counterexample n = 0, m = 0, s = 1): the invariant `n == 0 ==> s == 0` was too weak to prove because it didn't also say m == 0. I changed it to `n == 0 ==> (s == 0 && m == 0)`. The function body was already right; the mistake was in the proof annotation.
