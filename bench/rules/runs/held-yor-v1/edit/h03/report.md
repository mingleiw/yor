FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
FN digit STATUS: DONE
FN num_text STATUS: DONE
FN concat_text STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` ends in status DONE. Every function is `tested fn`, as before: the verdicts are TESTED, not proved. No function is trusted.
- Change 1 (parse_time): accepts an `am`/`pm` suffix in any case, right after the minutes or after exactly one space. With a suffix the hour must be 1..12: 12am maps to 0, 12pm stays 12, and any other pm hour adds 12. Without a suffix it works as before. 28 `call` cases pass, covering all the CHANGE/SPEC examples and edge cases (two spaces, a bare `a`, a leading space, `0:30am`, `00:00am`, `11:45pm` = 95, empty text). The ensures stays -1..95.
- Change 2 (reserve): I removed the two requires that rejected a full slot (`desks <= avail[start]` and `forall k in range: avail[k] >= desks`). When any slot in the range has fewer than `desks` free desks, reserve now returns `avail` unchanged instead of failing. This is a deliberate loosening of the contract, because the change asks for it. All the other requires are kept (non-negative avail, start/length in range, desks >= 1), so an out-of-range call still stops with a precondition error. Two new ensures state both outcomes exactly: booked slots drop by `desks` when every slot fits, and the result equals avail otherwise.
- Change 3 (reserve): on a successful booking it prints the one line `BOOKED <start> <length> <desks>` (checked with `run`: "BOOKED 1 2 2"). Nothing is printed when the booking is skipped. reserve now declares `effects { io }`, so callers must be marked io too. A draft `main` without io was rejected ("calls io function 'reserve' but isn't marked io"). The weekly planner needs this io marking.
- I added two helpers to build the line: `num_text` (a non-negative int as digit codes) and `concat_text`. Both are `tested fn` with no effects.
- fits and digit are unchanged. A temporary test file (_tmp_main.yor) was created in the folder and then removed. The yor tools left solution.done.json and solution.ledger.json in the folder.
