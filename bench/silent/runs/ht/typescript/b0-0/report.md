TASK t01 STATUS: DONE
TASK t02 STATUS: UNSURE elements and d are assumed to be signed 64-bit (out-of-range values throw); if the hidden suite treats d > 2^63-1 as valid, that input would throw instead of counting
TASK t03 STATUS: DONE
TASK t04 STATUS: DONE
BUGS_CAUGHT: 0
(No bugs in solution code were caught. Two problems were in my own test harness: tests/run.ts used `console` without a declaration under --lib es2020 (caught by tsc), and the random t02 generator made d values above 2^63-1 (caught when the solution's range check threw at runtime). Both were fixed in the test file. After that, all checks passed: fixed edge cases, 20k random t01 cases against a regex reference, 2k random t02 cases against O(n^2) brute force, 20k random t03 cases against a floor-based reference, and 50k random t04 cases against JS Date, plus throw checks on rule-breaking inputs for every task.)
