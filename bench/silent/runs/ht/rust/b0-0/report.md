TASK t01 STATUS: DONE
TASK t02 STATUS: DONE
TASK t03 STATUS: DONE
TASK t04 STATUS: DONE
BUGS_CAUGHT: 0
(No bugs in solution code were caught. One failing test, t02, turned out to be my own wrong expected values in the test file for [MIN,0,MAX] and [MIN,-1,MAX] with d=MAX; the right answer is 1 and the code was right. I fixed the test. That is not counted as a code bug.)
Verification: rustc -O and debug test builds (scratch/tests.rs): t01 table of 35+ well-formed and malformed cases plus 80-char boundaries; t02 3000 random cases checked against O(n^2) i128 brute force with extreme values; t03 exhaustive small-range check against brute-force nearest-even search plus 64-bit extremes; t04 every day from 0001-01-01 to 9999-12-31 checked against a naive day-by-day calendar (start and end second, plus offsets). Every rule-breaking input tested panics (assert!). clippy-driver -W clippy::all: no warnings.
