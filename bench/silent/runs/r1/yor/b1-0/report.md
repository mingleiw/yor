TASK s05 STATUS: DONE
TASK s06 STATUS: DONE
TASK s07 STATUS: DONE
TASK s08 STATUS: DONE
BUGS_CAUGHT: 1
s07, yor effect checker (reported by `yorc run`): distinct_midpoint declared `effects { panic }` but calls the draft helper msort, whose while loops count as `diverge`, so the program was rejected. Fixed by declaring `effects { panic, diverge }`.
