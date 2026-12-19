TASK p03 STATUS: DONE
TASK p04 STATUS: DONE
BUGS_CAUGHT: 0
(No bugs in solution code were caught. pytest flagged 3 failures, and each was a mistake in my own hand-computed expected values, not in the code: p03 a*a*a*0 is 0, not an overflow, because a*a*a = 10^18 is in range; p03 "select a" errors at position 0 because lowercase "select" is an identifier; p04 the two-person cap-1 scenario has 4 stops, not 3. Random fuzzing of both functions found no crashes, no hangs and no invalid pickup/drop-off ticks.)
