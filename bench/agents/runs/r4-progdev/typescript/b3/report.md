TASK p05 STATUS: DONE
TASK p06 STATUS: UNSURE two readings of the spec are judgment calls: a define nested in another form raises error 6 only when that define is evaluated (not by a check before the program runs); in (define (name p1 ... pk) e) only p1..pk must be distinct, so name may repeat a parameter. All 38 own tests pass.
BUGS_CAUGHT: 0
