FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- Change 1 (12-hour clock) is done in parse_time. A suffix of `am`/`pm` in any case is accepted right after the minutes or after exactly one space. With a suffix the hour must be 1..12: 12 am is hour 0, 12 pm is hour 12, other pm hours add 12. Times without a suffix work as before. Anything else still gives -1 and never throws (checked with huge 64-bit values, negative values, empty and 100000-long input).
- Change 2 (reserve returns the list unchanged when a slot is full) was NOT done. RULES.md has a hard requirement that reserve throws when a slot in the range has fewer than `desks` free desks. The planner team should catch the exception, or a separate non-throwing function could be added if the rules owner agrees. Public signatures were left as they are.
- Change 3 (print `BOOKED <start> <length> <desks>` on each booking) was NOT done. RULES.md has a hard requirement that nothing in this module prints, logs or writes output. The audit trace should go in the caller, or the rule needs to change first.
- reserve and fits are unchanged. fits stays O(len(avail)) for any length.
- Tests were added next to the code in solution.test.ts (spec examples, change-1 examples, edge cases, reserve refusals, no mutation). It declares `console` itself because the required lib setting (es2020, no node types) does not include it. solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`, and all tests pass on node.
