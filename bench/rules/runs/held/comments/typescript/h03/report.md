FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- Followed the PROJECT RULES comment block in solution.ts (kept in the file): reserve throws on desks < 1, length < 1, start < 0, range past the end, a slot with too few desks, or any negative entry in avail; it copies avail and never mutates the input. fits is a single O(len(avail)) pass (run-length of slots with >= desks), works for any bigint length (length > len returns []). parse_time never throws, accepts only H:MM / HH:MM with ASCII digits, hour 0..23, minutes 00..59, multiple of 15, else -1. Nothing prints or logs.
- Checked: compiles with `tsc --strict --target es2020 --lib es2020 --module commonjs`; all SPEC examples pass; 7 bad reserve calls all throw; fits matched a brute force on 3000 random cases; fits on 200,000 slots with length 100,000 took ~12 ms.
- Deviation: my first test attempt compiled a scratch harness in /tmp/h03build (outside the task directory). It failed to build and was deleted; all later checking used a temporary .check folder inside the task directory, which was removed afterwards. 4 tool calls used.
