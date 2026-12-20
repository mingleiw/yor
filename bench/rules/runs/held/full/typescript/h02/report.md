FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests are in solution.test.ts next to the code (spec examples, edge cases, throw cases, no-mutation checks); all pass on node 22. The test file was compiled without @types/node (not installed, no npm allowed), so tsc reports a missing 'node' type library for it only; the emitted JS runs fine. The test file prints pass/fail; the module itself prints nothing.
- Constant-time rule: has_code and redeem always scan every stored code and compute matches with branch-free 64-bit arithmetic (no early exit, no `if` on a stored code). redeem replaces only the first match using a running "found" mask. JS bigint arithmetic is not guaranteed constant-time at the engine level; this is the best a TS program can do.
- has_code range-checks entries without a per-entry branch, then throws once if any entry was bad. Error messages contain no stored code values.
- redeem does not validate `codes` (spec says it is a valid list) and never throws on any text; a text that fails to parse (-1) is masked so it can never match a used (-1) code. It always returns a new array and never modifies the input.
- Signatures unchanged; no dependencies.
