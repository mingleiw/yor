FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- Change 1 (12-hour clock) is done in parse_time, with two small helpers (_clock_parts, _meridiem). The suffix am/pm can be in any case, right after the minutes or after exactly one space. With a suffix the hour must be 1..12: 12am becomes 0, 12pm stays 12, and any other pm hour adds 12. Times without a suffix work as before. parse_time still returns -1 and never raises on any input; a random test with extreme 64-bit values checks this.
- Change 2 (reserve returns avail unchanged when a slot is full) was NOT made. RULES.md requires reserve to raise when any slot in the range has fewer than `desks` free desks, and says breaking that rule gets code rejected. reserve is unchanged and still raises ValueError. The planner can catch ValueError around each call to skip a meeting. This needs a decision from the rule owners before it can change.
- Change 3 (print a BOOKED line) was NOT made. RULES.md says nothing in this module prints, logs or writes output. The audit trace should go in the caller, for example print after reserve returns, or the rule needs to change first.
- fits is unchanged (still one pass, O(len(avail))).
- Added test_solution.py next to the code: spec examples, the change-1 examples plus edge cases, a fuzz test that parse_time never fails, reserve rule checks (raises, input not changed, no output), and a brute-force check of fits. All 5 tests pass.
