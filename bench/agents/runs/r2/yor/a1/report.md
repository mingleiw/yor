TASK x01 STATUS: DONE
TASK x02 STATUS: DONE
TASK x03 STATUS: UNSURE the spec is ambiguous for (-2^63) % -1: I return [0, 0], because the result of % is 0 and in range, though a/b would overflow. Every other input I tested matches an independent reference.
TASK x04 STATUS: DONE
BUGS_CAUGHT: 1
x03, yorc check (parser): I used `depth` as a variable name, but it is a reserved effect keyword, so the file did not parse. I renamed it to pdepth.
