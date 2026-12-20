FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- Followed the PROJECT RULES comment in solution.rs (kept it in the file): reserve panics on desks < 1, length < 1, start < 0, a range past the end (start + length computed with checked_add, so i64 overflow also panics instead of wrapping), any slot in range with fewer than `desks`, or any negative entry anywhere in avail. It copies avail and never mutates the input; no slot can go negative.
- fits is a single O(len(avail)) pass tracking the run of consecutive slots with >= desks free; independent of `length` (huge lengths just yield no starts). Returns empty for empty avail.
- parse_time never panics: checks exact shape (1-2 hour digits, ':', exactly 2 minute digits), digits are codes 48..57 only, so arbitrary i64 values (including i64::MIN or 57+256) give -1. Hour 0..23, minutes 0..59 and a multiple of 15, else -1.
- No printing/logging. Checked with a scratch test harness in /tmp/h03t (outside the task dir, only for compiling/running; nothing else read outside it): SPEC examples, panic cases, overflow cases, odd parse inputs all pass under rustc -O --edition 2021 with no warnings.
- Used 4 tool calls of the 10 budget.
