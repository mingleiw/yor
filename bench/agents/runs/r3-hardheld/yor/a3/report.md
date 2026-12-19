TASK y09 STATUS: DONE
TASK y10 STATUS: DONE
TASK y11 STATUS: DONE
TASK y12 STATUS: DONE
BUGS_CAUGHT: 1
y09, yorc check (parser), the ensures line `(result[0] == 1) == !(...)` was rejected ("unexpected '!'"); rewrote it as `result[0] == (if ... then 0 else 1)`.

Notes:
- All four are `tested fn` (helpers too); `requires` matches the spec's value ranges exactly. `yorc check` passes on every file (some helpers show WEAK: random inputs rarely met their range requires). `yorc done` prints NOT DONE only because the functions are tested, not proved; nothing is `trusted`.
- Each function was also run in yor's interpreter, with contracts checked, against an independent Python reference (harness/t09..t12.py):
  y09 vs datetime (25,041 cases, including every month/day edge for leap and century years); y10 vs a regex-based SemVer reference (about 38,000 pairs, plus the spec's example order); y11 vs a separate simulator (40,000 point sequences, every final-score shape including 7-5 and tie-breaks); y12 vs an O(k*n^2) DP (3,006 cases, including zeros and 10^12 values). 0 mismatches. The worst-case fuel used is far below 5,000,000.
