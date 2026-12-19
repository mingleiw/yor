TASK x13 STATUS: DONE
TASK x14 STATUS: DONE
TASK x15 STATUS: DONE
TASK x16 STATUS: DONE
BUGS_CAUGHT: 2
x14, yorc check (random property tests): the cache arrays were allocated with [0; cap], so a huge random cap exhausted memory (the check process was killed); now sized min(cap, number of ops).
x16, yorc check (parser): used an if-then-else expression in a pure fn, which yor does not have; rewrote weeks_in_year as a tested fn with statements.
