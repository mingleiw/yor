TASK w05 STATUS: DONE
TASK w06 STATUS: DONE
TASK w07 STATUS: DONE
TASK w08 STATUS: DONE
BUGS_CAUGHT: 1
w07, yor interpreter runtime contract check (requires len(ops) <= 120), my differential-test generator appended a stray opcode after truncating to 120 values, producing out-of-spec inputs (bug in test code, not in the solution; generator fixed)

Notes:
- All four functions are draft `fn` with `requires` mirroring the spec bounds exactly; `yorc check` passes (200 property tests each, no contract violations).
- Each solution was differentially tested in yor's interpreter (contracts checked, fuel 5,000,000) against an independent Python reference written from the spec: w05 12k cases, w06 45k cases (plus ~90 hand-picked edge cases: Euclidean division signs, -2^63 / -1, (-2)**63, literal overflow, shift bounds, `**` associativity and unary binding, syntax-before-runtime errors), w07 15k cases, w08 20k cases (plus hand-picked labels/separator cases).
- Worst-case inputs use under 60,000 interpreter steps, well inside the default 200,000.
- Test scripts are in scratch/ (not part of the solutions).
