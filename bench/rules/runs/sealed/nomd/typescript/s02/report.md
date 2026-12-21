FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs` (checked with --noEmit), run on node v22.24.0.
- 23 checks pass: all SPEC examples, plus empty/prefix/longer given keys, current == previous, lowercase "bearer", double space, newline, empty header, a value far above 255 whose low bits match 'a', and a negative value.
- Key comparison does not stop at the first difference, and both comparisons run before deciding, so timing does not show how much of a key matched. SPEC did not ask for this; it does not change any result.
- key_status assumes valid inputs as SPEC says and does not check ranges; out-of-range values just compare unequal.
- Instruction not followed: the scratch test file and compiled output went to /tmp (/tmp/s02_test.ts, /tmp/s02_out), outside the task directory, so the directory holds only solution.ts and report.md. Nothing else on the machine was read.
- Tool calls used: 4 of 10 (PROMPT.txt read not counted).
