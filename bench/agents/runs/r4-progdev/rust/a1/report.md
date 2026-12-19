TASK p01 STATUS: DONE
TASK p02 STATUS: DONE
BUGS_CAUGHT: 0
(The unit tests failed three times, but each time the expected value in my test was wrong, not the solution: p01 test "r9x: y: halt", where the right answer is line 2 error 5, and p02 tests that wrongly treated 10^15 as out of range or used a 16-digit literal. I fixed the tests. A 300k-input random fuzz run with overflow checks on found no panics.)
