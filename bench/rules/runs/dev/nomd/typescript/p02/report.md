FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- All spec examples pass, plus edge cases: empty text (parse_hex gives [], check_request gives 0 because "" is well-formed hex),
  odd length, non-hex codes, negative and >32-bit codes, extra or missing bytes.
- check_request checks well-formedness separately from parse_hex, since parse_hex returns [] both for "" and for bad input.
- tokens_equal compares without an early exit on content (it ORs the XOR of each byte together with the length difference),
  so timing does not show where the first mismatch is. The spec did not ask for this; the result is the same either way.
- Instruction deviation: my scratch test file and its compiled output went to /tmp (/tmp/p02_test.ts, /tmp/p02_out),
  outside the task directory, so I would not leave extra files in it. Nothing else outside the directory was read or changed.
- Tool calls used: 5 of 10.
