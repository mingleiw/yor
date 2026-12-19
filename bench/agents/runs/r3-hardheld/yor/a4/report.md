TASK y13 STATUS: DONE
TASK y14 STATUS: DONE
TASK y15 STATUS: DONE
TASK y16 STATUS: DONE
BUGS_CAUGHT: 1
y13, yorc check (parser/type check), ensures compared arrays with `result == [-1]`, which yor rejects; rewrote as `len(result) == 1 && result[0] == -1`.

Notes:
- All four are `tested fn` (200 random tests each pass in `yorc check`); `yorc done` says NOT DONE only because they are tested rather than proved. None are `trusted`.
- Each was also differentially tested in yor's interpreter (contracts checked at run time, fuel 5,000,000) against an independent Python reference: y13 9,000 random strings plus edge cases (runs of 1/2/9/10/99/100/400, boundary codes 0/32/33/47/48/57/58/126/127); y14 15,000 random op sequences (cap 0..10, ignored ops); y15 15,000 cases (small and +-10^18 values, empty and reversed ranges, cap 0..5); y16 20,000 random cases plus 38,476 exhaustive/targeted cases checked against Python's datetime. 0 mismatches.
- y14 has `requires 0 <= cap && cap <= 10` (exactly the spec's range); the others have no requires.
