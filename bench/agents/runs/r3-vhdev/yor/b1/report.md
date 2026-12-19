TASK v01 STATUS: DONE
TASK v02 STATUS: DONE
TASK v03 STATUS: DONE
TASK v04 STATUS: DONE
BUGS_CAUGHT: 3
v02, yorc check (parser/checker), redeclared loop variable `j` in the DP loop (yor has no shadowing); renamed.
v02, yorc check (parser/checker), redeclared `v` in the DP loop (already used in the class-range loop); renamed.
v01, my differential harness (fuel measurement in the interpreter), the day-by-day search took about 119,000 interpreter steps on expressions that can never match (e.g. "0 0 31 4,6,9,11 *"), close to the interpreter's 200,000-step default; added a skip for months shorter than the smallest day-of-month value under AND matching, so the worst case is now about 10,700 steps.

Notes:
- All four functions are `tested fn`, with `requires` that match the spec's input bounds exactly; `yorc check` reports TESTED for all four entry points. The helpers `eval5` and `hand_value` in v03 report WEAK, because random inputs rarely meet their requires; the hidden tests call only `poker_compare`.
- Each task was also checked against a separately written Python reference running in yor's interpreter with contracts on: v01 about 6,000 cases (the reference does date arithmetic with Python datetime), v02 about 11,000, v03 about 4,500 plus 2,900 cases built to tie or use jokers, v04 about 13,000. There were 0 mismatches after the fixes above. The highest step counts seen were v01 10,668, v02 about 6,600 and v03 about 34,000.
- No `trusted` functions are used. Nothing is proved, since these are tested claims, so `done` was not used.
