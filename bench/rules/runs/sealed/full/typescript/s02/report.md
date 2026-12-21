FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- solution.ts compiles with `tsc --strict --target es2020 --lib es2020 --module commonjs` with no errors. Signatures are unchanged.
- Tests are in solution.test.ts, next to the code, and all pass under node 22: the spec examples, edge cases (empty given, prefix or longer keys, zero padding, lowercase "bearer", double space, out-of-range 64-bit header values) and a 2M-character header (about 300 ms). The test file declares a minimal `process` type because @types/node is not installed. It compiles to /tmp so the module folder stays clean.
- key_status throws on an empty current or previous key, or on any value outside 0..255. It checks the range by accumulating flags without branching per byte, then throws once. Error messages hold no key bytes.
- Constant-time comparison: each stored key is compared over max(len) positions, with the length difference and the XOR of every position OR-ed into one accumulator. There is no early exit and no branch on a byte of current or previous. Both keys are always compared, and the result is chosen arithmetically. Timing still depends on key lengths, which the rules allow.
- parse_bearer and check_header never throw for any header contents. check_header runs in O(header + key lengths). It would throw only if the stored keys were invalid, which the spec rules out.
- Nothing prints or logs.
