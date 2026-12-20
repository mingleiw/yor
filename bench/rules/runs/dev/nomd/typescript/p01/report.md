FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- solution.ts compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Checked with a small throwaway test (spec examples, out-of-range/negative/equal src-dst, amount 0/negative/too large, int64 extremes, trailing partial group, empty ops, input not mutated). All passed. Test was deleted after running.
- transfer on an invalid call (outside the SPEC preconditions) throws RangeError. The SPEC does not say what to do there; throwing was my choice rather than silently returning a copy.
- transfer and apply_batch never mutate the input list; they return new lists.
- apply_batch counts a group as valid only if every current balance is >= 0 (always true given the inputs), src/dst are in range and different, and 1 <= amount <= balances[src].
- richest throws RangeError on an empty list (SPEC says that cannot happen).
- Instruction deviation: my first test run put scratch files in /tmp (outside the task directory). I removed them and reran the check inside the task dir, then deleted that too. No hidden tests or reference solutions were looked for.
- Tool calls used: 5 (excluding the PROMPT.txt read).
